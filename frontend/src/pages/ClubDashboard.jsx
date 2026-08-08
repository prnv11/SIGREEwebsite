import { useEffect, useState } from "react";
import { api } from "../api.js";

export default function ClubDashboard() {
  const [tab, setTab] = useState("config");
  const [tenures, setTenures] = useState([]);
  const [tenureId, setTenureId] = useState(null);
  const [events, setEvents] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get("/tenure").then((data) => {
      setTenures(data);
      if (data.length) setTenureId(data[0].id);
    }).catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    if (!tenureId) return;
    api.get(`/event?tenure_id=${tenureId}`).then(setEvents).catch((e) => setError(e.message));
  }, [tenureId]);

  return (
    <div className="container">
      <h1>Club Dashboard</h1>
      {error && <p className="error">{error}</p>}

      <div className="tabs">
        <button className={tab === "config" ? "" : "inactive"} onClick={() => setTab("config")}>
          Event Config
        </button>
        <button className={tab === "orders" ? "" : "inactive"} onClick={() => setTab("orders")}>
          Orders
        </button>
      </div>

      {tab === "config" && <ConfigTab tenureId={tenureId} events={events} setEvents={setEvents} />}
      {tab === "orders" && <OrdersTab events={events} />}
    </div>
  );
}

function ConfigTab({ tenureId, events, setEvents }) {
  const [form, setForm] = useState({
    name: "", event_date: "", order_deadline: "", color_theme: "", design_notes: "",
    cancellation_allowed: true,
  });
  const [error, setError] = useState("");

  async function createEvent() {
    setError("");
    try {
      const created = await api.post("/event", { ...form, tenure_id: tenureId });
      setEvents([...events, created]);
      setForm({ name: "", event_date: "", order_deadline: "", color_theme: "", design_notes: "", cancellation_allowed: true });
    } catch (e) {
      setError(e.message);
    }
  }

  return (
    <div className="card">
      <h3>New event</h3>
      {error && <p className="error">{error}</p>}
      <input placeholder="Event name" value={form.name}
        onChange={(e) => setForm({ ...form, name: e.target.value })} />
      <label>Event date</label>
      <input type="date" value={form.event_date}
        onChange={(e) => setForm({ ...form, event_date: e.target.value })} />
      <label>Order deadline (must be before event date)</label>
      <input type="datetime-local" value={form.order_deadline}
        onChange={(e) => setForm({ ...form, order_deadline: e.target.value })} />
      <input placeholder="Colour theme" value={form.color_theme}
        onChange={(e) => setForm({ ...form, color_theme: e.target.value })} />
      <textarea placeholder="Design notes" value={form.design_notes}
        onChange={(e) => setForm({ ...form, design_notes: e.target.value })} />
      <label>
        <input type="checkbox" style={{ width: "auto" }} checked={form.cancellation_allowed}
          onChange={(e) => setForm({ ...form, cancellation_allowed: e.target.checked })} />
        {" "}Allow cancellations for this event
      </label>
      <button onClick={createEvent}>Create event</button>

      <h3 style={{ marginTop: "2rem" }}>Existing events</h3>
      {events.map((e) => (
        <div key={e.id} className="card">
          <strong>{e.name}</strong> — {e.event_date}
          <div>Order deadline: {new Date(e.order_deadline).toLocaleString()}</div>
        </div>
      ))}
    </div>
  );
}

function OrdersTab({ events }) {
  const [eventId, setEventId] = useState(events[0]?.id || null);
  const [orders, setOrders] = useState([]);
  const [tally, setTally] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    if (events.length && !eventId) setEventId(events[0].id);
  }, [events]);

  useEffect(() => {
    if (!eventId) return;
    api.get(`/order/event/${eventId}/all`).then(setOrders).catch((e) => setError(e.message));
    api.get(`/order/event/${eventId}/tally`).then(setTally).catch((e) => setError(e.message));
  }, [eventId]);

  return (
    <div>
      {error && <p className="error">{error}</p>}
      <select value={eventId || ""} onChange={(e) => setEventId(Number(e.target.value))}>
        {events.map((e) => (
          <option key={e.id} value={e.id}>{e.name}</option>
        ))}
      </select>

      <div className="card">
        <h3>Dish tally (what the kitchen needs)</h3>
        {tally.map((t) => (
          <div key={t.name}>{t.name}: {t.total_quantity}</div>
        ))}
      </div>

      <div className="card">
        <h3>Orders</h3>
        {orders.map((o) => (
          <div key={o.id} style={{ borderBottom: "1px solid #eee", padding: "0.5rem 0" }}>
            #{o.id} — {o.customer_name} ({o.customer_id}, {o.customer_phone}) — ₹{o.total_amount} — {o.status}
          </div>
        ))}
      </div>
    </div>
  );
}
