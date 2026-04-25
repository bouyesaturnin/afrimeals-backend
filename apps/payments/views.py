import stripe
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsClient
from apps.orders.models import Order

stripe.api_key = settings.STRIPE_SECRET_KEY


class CreateCheckoutSessionView(APIView):
    """
    POST /api/payments/create-checkout-session/
    Body : {"order_id": 42}

    Crée une Stripe Checkout Session pour une commande existante.
    Retourne l'URL de paiement Stripe.
    """
    permission_classes = [IsClient]

    def post(self, request):
        order_id = request.data.get('order_id')
        if not order_id:
            return Response(
                {'detail': 'order_id est requis.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Récupère la commande du client connecté
        try:
            order = Order.objects.prefetch_related('items').get(
                pk=order_id,
                client=request.user,
            )
        except Order.DoesNotExist:
            return Response(
                {'detail': 'Commande introuvable.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Bloque si déjà payée ou annulée
        if order.is_paid:
            return Response(
                {'detail': 'Cette commande est déjà payée.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if order.status == Order.Status.CANCELLED:
            return Response(
                {'detail': 'Impossible de payer une commande annulée.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Construction des line_items Stripe
        line_items = [
            {
                'price_data': {
                    'currency': 'eur',
                    'unit_amount': int(item.unit_price * 100),  # centimes
                    'product_data': {
                        'name': item.name,
                        'description': f'x{item.quantity}',
                    },
                },
                'quantity': item.quantity,
            }
            for item in order.items.all()
        ]

        # Frais de livraison comme ligne séparée
        if order.delivery_fee > 0:
            line_items.append({
                'price_data': {
                    'currency': 'eur',
                    'unit_amount': int(order.delivery_fee * 100),
                    'product_data': {'name': 'Frais de livraison'},
                },
                'quantity': 1,
            })

        frontend_url = settings.FRONTEND_URL

        try:
            session = stripe.checkout.Session.create(
                payment_method_types=['card'],
                line_items=line_items,
                mode='payment',
                success_url=f'{frontend_url}/payment/success?order_id={order.pk}&session_id={{CHECKOUT_SESSION_ID}}',
                cancel_url=f'{frontend_url}/payment/cancel',
                metadata={
                    'order_id': str(order.pk),
                    'client_id': str(request.user.pk),
                },
                customer_email=request.user.email,
            )
        except stripe.error.StripeError as e:
            return Response(
                {'detail': f'Erreur Stripe : {str(e)}'},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        # Sauvegarde l'ID de session sur la commande
        order.stripe_session_id = session.id
        order.save(update_fields=['stripe_session_id'])

        return Response({'url': session.url})


@method_decorator(csrf_exempt, name='dispatch')
class StripeWebhookView(APIView):
    """
    POST /api/payments/webhook/
    Endpoint appelé par Stripe — authentifié par signature HMAC, pas par JWT.
    """
    authentication_classes = []
    permission_classes     = []

    def post(self, request):
        payload   = request.body
        sig_header = request.META.get('HTTP_STRIPE_SIGNATURE', '')

        try:
            event = stripe.Webhook.construct_event(
                payload,
                sig_header,
                settings.STRIPE_WEBHOOK_SECRET,
            )
        except ValueError:
            return Response({'detail': 'Payload invalide.'}, status=status.HTTP_400_BAD_REQUEST)
        except stripe.error.SignatureVerificationError:
            return Response({'detail': 'Signature invalide.'}, status=status.HTTP_400_BAD_REQUEST)

        # Traitement des événements
        if event['type'] == 'checkout.session.completed':
            self._handle_checkout_completed(event['data']['object'])

        elif event['type'] == 'checkout.session.expired':
            self._handle_checkout_expired(event['data']['object'])

        return Response({'status': 'ok'})

    def _handle_checkout_completed(self, session):
        order_id = session.get('metadata', {}).get('order_id')
        if not order_id:
            return

        try:
            order = Order.objects.get(pk=order_id)
        except Order.DoesNotExist:
            return

        order.is_paid              = True
        order.stripe_payment_intent = session.get('payment_intent', '')
        order.save(update_fields=['is_paid', 'stripe_payment_intent', 'updated_at'])

    def _handle_checkout_expired(self, session):
        """Si la session Stripe expire, on peut notifier ou laisser la commande en pending."""
        order_id = session.get('metadata', {}).get('order_id')
        if not order_id:
            return
        # Optionnel : annuler la commande automatiquement
        # Order.objects.filter(pk=order_id, status=Order.Status.PENDING).update(
        #     status=Order.Status.CANCELLED
        # )
