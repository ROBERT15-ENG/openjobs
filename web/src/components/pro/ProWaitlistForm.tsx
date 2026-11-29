"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";

const WAITLIST_EMAIL =
  process.env.NEXT_PUBLIC_PRO_WAITLIST_EMAIL?.trim() ||
  process.env.NEXT_PUBLIC_CONTACT_EMAIL?.trim() ||
  "jobs@openjobs.com";

export default function ProWaitlistForm() {
  const [email, setEmail] = useState("");
  const [status, setStatus] = useState<
    "idle" | "opening" | "done" | "error"
  >("idle");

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
    setStatus("opening");

    let finished = false;
    const finish = (next: "done" | "idle") => {
      if (finished) return;
      finished = true;
      document.removeEventListener("visibilitychange", onHide);
      window.removeEventListener("blur", onBlur);
      setStatus(next);
    };

    const onHide = () => {
      if (document.visibilityState === "hidden") finish("done");
    };
    const onBlur = () => finish("done");

    document.addEventListener("visibilitychange", onHide);
    window.addEventListener("blur", onBlur);

    window.setTimeout(() => {
      if (!finished) finish("idle");
    }, 4000);

    window.location.href = `mailto:${WAITLIST_EMAIL}?subject=${subject}&body=${body}`;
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
      {status === "opening" ? (
        <p className="form-hint" role="status">
          Opening your email app…
        </p>
      ) : null}
      {status === "done" ? (
        <p className="form-hint form-hint--ok" role="status">
          When your message is sent, you are on our manual waitlist until
          automated signup is ready.
        </p>
      ) : null}
      {status === "idle" ? (
        <p className="form-hint">
          We will use your email only to contact you about OpenJobs Pro. No
          payment is required. See our{" "}
          <Link href="/privacy">privacy notice (draft)</Link>.
        </p>
      ) : null}
      <button type="submit" className="btn btn-primary">
        Join the waitlist
      </button>
    </form>
  );
}