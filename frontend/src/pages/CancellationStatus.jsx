import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "../api.js";

export default function CancellationStatus() {
  const { id } = useParams(); // order id
  const [order, setOrder] = useState(null);
  const [cancellation, setCancellation] = useState(null);
  const [reason, setReason] = useState("");
  const [secretaryPhone, setSecretaryPhone] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    api.get(`/order/${id}`).then(setOrder).catch((e) => setError(e.message));
  }, [id]);

  useEffect(() => {
    if (!order) return;
    api.get(`/event/${order.event_id}`)
      .then((event) => api.get(`/tenure/${event.tenure_id}/positions`))
      .then((positions) => {
        const secretary = positions.find((p) => p.role_name === "SECRETARY");
        if (secretary) setSecretaryPhone(secretary.phone || "");
      })
      .catch(() => {}); // non-critical — call button just won't show a number
  }, [order]);

  async function requestCancellation() {
    setError("");
    try {
      const cr = await api.post("/cancellation/request", { order_id: Number(id), reason });
      setCancellation(cr);
    } catch (e) {
      setError(e.message);
    }
  }

  async function escalate() {
    setError("");
    try {
      const updated = await api.post(`/cancellation/${cancellation.id}/escalate`, {});
      setCancellation(updated);
    } catch (e) {
      setError(e.message);
    }
  }

  if (!order) return <div className="container">{error ? <p className="error">{error}</p> : "Loading..."}</div>;

  return (
    <div className="container">
      <h1>Manage order #{order.id}</h1>
      {error && <p className="error">{error}</p>}
      <div className="card">
        <div>Status: <strong>{order.status}</strong></div>
        <div>Total: ₹{order.total_amount}</div>
      </div>

      {order.status === "CONFIRMED" && !cancellation && (
        <div className="card">
          <h3>Request cancellation</h3>
          <textarea placeholder="Reason for cancellation" value={reason}
            onChange={(e) => setReason(e.target.value)} />
          <button onClick={requestCancellation} disabled={!reason}>Submit request</button>
        </div>
      )}

      {cancellation && (
        <div className="card">
          <h3>Cancellation request status: {cancellation.status}</h3>

          {cancellation.status === "PENDING" && (
            <p>Waiting on the Secretary to review your request.</p>
          )}

          {cancellation.status === "REJECTED" && (
            <>
              <p>Your request was rejected. If you still want to cancel, call the Secretary directly.</p>
              {secretaryPhone ? (
                <a href={`tel:${secretaryPhone}`}>
                  <button>Call Secretary ({secretaryPhone})</button>
                </a>
              ) : (
                <p>Secretary's contact number isn't available right now.</p>
              )}
              <button style={{ marginLeft: "0.5rem" }} onClick={escalate}>
                I've called — still want to cancel
              </button>
            </>
          )}

          {cancellation.status === "ESCALATED" && (
            <p>The Secretary has your request after your call and will make a final decision.</p>
          )}

          {cancellation.status === "APPROVED" && (
            <p>Approved — your refund has been issued to your original payment method.</p>
          )}
        </div>
      )}
    </div>
  );
}
