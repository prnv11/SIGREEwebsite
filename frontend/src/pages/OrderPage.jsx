import { useEffect, useState } from "react";
import { api } from "../api.js";

export default function OrderPage() {
  const [events, setEvents] = useState([]);
  const [eventId, setEventId] = useState(null);
  const [menu, setMenu] = useState([]);
  const [quantities, setQuantities] = useState({});
  const [customer, setCustomer] = useState({ name: "", id: "", phone: "" });
  const [error, setError] = useState("");
  const [confirmedOrderId, setConfirmedOrderId] = useState(null);

  useEffect(() => {
    api.get("/event").then(setEvents).catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    if (!eventId) return;
    api.get(`/menu/event/${eventId}`).then(setMenu).catch((e) => setError(e.message));
  }, [eventId]);

  const selectedEvent = events.find((e) => e.id === eventId);
  const deadlinePassed =
    selectedEvent && new Date() > new Date(selectedEvent.order_deadline);

  const total = menu.reduce(
    (sum, item) => sum + (quantities[item.id] || 0) * item.price,
    0
  );

  async function placeOrder() {
    setError("");
    try {
      const items = Object.entries(quantities)
        .filter(([, qty]) => qty > 0)
        .map(([menu_item_id, quantity]) => ({ menu_item_id: Number(menu_item_id), quantity }));

      if (items.length === 0) throw new Error("Add at least one item");

      const order = await api.post("/order", {
        event_id: eventId,
        customer_name: customer.name,
        customer_id: customer.id,
        customer_phone: customer.phone,
        items,
      });

      const rzpOrder = await api.post("/payment/create-order", { order_id: order.id });

      const rzp = new window.Razorpay({
        key: import.meta.env.VITE_RAZORPAY_KEY_ID,
        amount: rzpOrder.amount,
        currency: rzpOrder.currency,
        order_id: rzpOrder.razorpay_order_id,
        name: "Sigree",
        handler: async function (response) {
          await api.post("/payment/verify", {
            order_id: order.id,
            razorpay_order_id: response.razorpay_order_id,
            razorpay_payment_id: response.razorpay_payment_id,
            razorpay_signature: response.razorpay_signature,
          });
          setConfirmedOrderId(order.id);
        },
        prefill: { name: customer.name, contact: customer.phone },
      });
      rzp.open();
    } catch (e) {
      setError(e.message);
    }
  }

  if (confirmedOrderId) {
    return (
      <div className="container">
        <div className="card">
          <h2>Order confirmed 🎉</h2>
          <p>Order #{confirmedOrderId}. Keep this number for reference.</p>
          <p>
            Need to cancel later?{" "}
            <a href={`/cancellation/${confirmedOrderId}`}>Manage your order</a>
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="container">
      <h1>Sigree — Order</h1>
      {error && <p className="error">{error}</p>}

      <select value={eventId || ""} onChange={(e) => setEventId(Number(e.target.value))}>
        <option value="">Select an event</option>
        {events.map((e) => (
          <option key={e.id} value={e.id}>
            {e.name} — {e.event_date}
          </option>
        ))}
      </select>

      {selectedEvent && deadlinePassed && (
        <p className="error">Ordering has closed for this event.</p>
      )}

      {selectedEvent && !deadlinePassed && (
        <>
          <div className="card">
            {menu.map((item) => (
              <div key={item.id} style={{ display: "flex", justifyContent: "space-between", marginBottom: "0.5rem" }}>
                <span>{item.name} — ₹{item.price}</span>
                <input
                  type="number"
                  min="0"
                  style={{ width: "70px" }}
                  value={quantities[item.id] || 0}
                  onChange={(e) =>
                    setQuantities({ ...quantities, [item.id]: Number(e.target.value) })
                  }
                />
              </div>
            ))}
            <strong>Total: ₹{total}</strong>
          </div>

          <div className="card">
            <input
              placeholder="Full name"
              value={customer.name}
              onChange={(e) => setCustomer({ ...customer, name: e.target.value })}
            />
            <input
              placeholder="College ID"
              value={customer.id}
              onChange={(e) => setCustomer({ ...customer, id: e.target.value })}
            />
            <input
              placeholder="Phone number"
              value={customer.phone}
              onChange={(e) => setCustomer({ ...customer, phone: e.target.value })}
            />
            <button onClick={placeOrder} disabled={total === 0}>
              Pay ₹{total}
            </button>
          </div>
        </>
      )}
    </div>
  );
}
