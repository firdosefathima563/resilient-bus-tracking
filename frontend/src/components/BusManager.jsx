import React, { useState } from "react";
import { api } from "../api.js";
import Icon from "../icons.jsx";

const EMPTY = { id: null, number: "", pin: "" };

export default function BusManager({ buses, headers, onDone, onDelete }) {
  const [form, setForm] = useState(EMPTY);
  const [error, setError] = useState("");

  async function save(event) {
    event.preventDefault();
    setError("");
    try {
      const body = { number: form.number.trim(), pin: form.pin || null };
      await api(form.id ? `/admin/buses/${form.id}` : "/admin/buses",
                { method: form.id ? "PUT" : "POST", body, headers });
      setForm(EMPTY);
      onDone(`Saved bus ${body.number}.`);
    } catch (e) {
      setError(e.message);
    }
  }

  return (
    <>
      <form className="card" onSubmit={save}>
        <h2>{form.id ? "Edit bus" : "Add a bus"}</h2>
        <label>Bus number
          <input required maxLength="40" value={form.number}
                 onChange={(e) => setForm({ ...form, number: e.target.value })} />
        </label>
        <label>{form.id ? "New driver PIN (leave empty to keep)" : "Driver PIN (4 or more characters)"}
          <input type="password" autoComplete="new-password" minLength="4" maxLength="32"
                 required={!form.id} value={form.pin}
                 onChange={(e) => setForm({ ...form, pin: e.target.value })} />
        </label>
        {error && <p className="notice offline" role="alert">{error}</p>}
        <button className="big start">Save bus</button>
        {form.id && <button type="button" className="secondary" onClick={() => setForm(EMPTY)}>Cancel</button>}
      </form>
      {buses.map((b) => (
        <div className="card row" key={b.id}>
          <span><Icon name="bus" /> <strong>{b.number}</strong>
            <small>ID {b.id}{b.trip_active ? " · running" : ""}</small></span>
          <span>
            <button className="round" aria-label={`Edit ${b.number}`}
                    onClick={() => setForm({ id: b.id, number: b.number, pin: "" })}>
              <Icon name="edit" size={16} /></button>
            <button className="round danger" aria-label={`Delete ${b.number}`}
                    onClick={() => onDelete(`/admin/buses/${b.id}`,
                      `Delete bus ${b.number} and all its recorded data?`)}>
              <Icon name="trash" size={16} /></button>
          </span>
        </div>
      ))}
    </>
  );
}
