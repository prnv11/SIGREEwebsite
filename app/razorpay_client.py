"""
Thin wrapper around the Razorpay SDK. Keys come from env — never hardcode
them. Test-mode keys (rzp_test_...) work identically to live keys for all
calls here, so this can be fully exercised before real KYC is complete.
"""
import os
import razorpay

_client = None


def get_client() -> razorpay.Client:
    global _client
    if _client is None:
        key_id = os.getenv("RAZORPAY_KEY_ID")
        key_secret = os.getenv("RAZORPAY_KEY_SECRET")
        if not key_id or not key_secret:
            raise RuntimeError("RAZORPAY_KEY_ID / RAZORPAY_KEY_SECRET not set in env")
        _client = razorpay.Client(auth=(key_id, key_secret))
    return _client


def create_order(amount_rupees: float, receipt: str) -> dict:
    client = get_client()
    return client.order.create({
        "amount": int(round(amount_rupees * 100)),  # paise
        "currency": "INR",
        "receipt": receipt,
    })


def verify_payment_signature(razorpay_order_id: str, razorpay_payment_id: str, razorpay_signature: str) -> bool:
    client = get_client()
    try:
        client.utility.verify_payment_signature({
            "razorpay_order_id": razorpay_order_id,
            "razorpay_payment_id": razorpay_payment_id,
            "razorpay_signature": razorpay_signature,
        })
        return True
    except razorpay.errors.SignatureVerificationError:
        return False


def refund_payment(razorpay_payment_id: str, amount_rupees: float) -> dict:
    client = get_client()
    return client.payment.refund(razorpay_payment_id, {
        "amount": int(round(amount_rupees * 100)),
    })
