import { useState } from "react";
import { api } from "../api.js";

export default function Login() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loggedIn, setLoggedIn] = useState(false);

  async function login() {
    setError("");
    try {
      const res = await api.post("/auth/login", { email, password });
      localStorage.setItem("sigree_token", res.access_token);
      localStorage.setItem("sigree_role", res.role_name);
      setLoggedIn(true);
    } catch (e) {
      setError(e.message);
    }
  }

  if (loggedIn) {
    return (
      <div className="container">
        <p>Logged in as {localStorage.getItem("sigree_role")}.</p>
      </div>
    );
  }

  return (
    <div className="container">
      <h1>Club login</h1>
      {error && <p className="error">{error}</p>}
      <div className="card">
        <input placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} />
        <input placeholder="Password" type="password" value={password}
          onChange={(e) => setPassword(e.target.value)} />
        <button onClick={login}>Log in</button>
      </div>
    </div>
  );
}
