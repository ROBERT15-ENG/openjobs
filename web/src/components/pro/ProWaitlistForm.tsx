"use client";

import { FormEvent, useState } from "react";

export default function ProWaitlistForm() {
  const [email, setEmail] = useState("");
  const [status, setStatus] = useState<"idle" | "done" | "error">("idle");

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    const trimmed = email.trim();
    if (!trimmed || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmed)) {
      setStatus("error");
      return;
    }
    const subject = encodeURIComponent("OpenJobs Pro waitlist");
    const body = encodeURIComponent(
      `Please add me to the OpenJobs Pro waitlist.\n\nEmail: ${trimmed}`,
    );
    window.location.href = `mailto:jobs@openjobs.com.au?subject=${subject}&body=${body}`;
    setStatus("done");
  }

  return (
    <form className="pro-waitlist" onSubmit={onSubmit}>
      <label className="field">
        <span className="field-label">Email</span>
        <input
          className="field-input"
          type="email"
          name="email"
          autoComplete="email"
          placeholder="you@example.com"
          value={email}
          onChange={(e) => {
            setEmail(e.target.value);
            if (status === "error") setStatus("idle");
          }}
          required
        />
      </label>
      {status === "error" ? (
        <p className="form-hint form-hint--error" role="alert">
          Enter a valid email address.
        </p>
      ) : null}
      {status === "done" ? (
        <p className="form-hint form-hint--ok" role="status">
          Your email app should open with a pre-filled message. Send it when you are
          ready — that adds you to our manual waitlist until automated signup is ready.
        </p>
      ) : (
        <p className="form-hint">
          We will use your email only to contact you about OpenJobs Pro. No payment
          is required to join the waitlist.
        </p>
      )}
      <button type="submit" className="btn btn-primary">
        Join the waitlist
      </button>
    </form>
  );
}