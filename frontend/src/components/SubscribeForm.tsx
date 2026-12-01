import { useState, type SubmitEvent } from "react";

const KIT_SIGNUP_URL = "https://app.kit.com/forms/10269868/subscriptions";

export default function SubscribeForm() {
  const [status, setStatus] = useState<"idle" | "submitting" | "success" | "error">("idle");
  const submitting = status === "submitting";

  async function subscribe(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting) return;

    const form = event.currentTarget;
    setStatus("submitting");

    try {
      const response = await fetch(form.action, {
        method: "POST",
        body: new FormData(form),
        headers: { Accept: "application/json", "X-CKJS-Version": "6" },
      });
      if (!response.ok || (await response.json()).status !== "success") {
        setStatus("error");
        return;
      }

      form.reset();
      setStatus("success");
    } catch {
      setStatus("error");
    }
  }

  return (
    <form action={KIT_SIGNUP_URL} method="post" onSubmit={subscribe} className="flex flex-wrap gap-2">
      <input
        type="email"
        name="email_address"
        required
        aria-label="Email address"
        readOnly={submitting}
        placeholder="you@example.com"
        onChange={() => setStatus("idle")}
        className="flex-999 max-w-full rounded-lg border border-border bg-surface px-3.5 py-2 text-sm placeholder:text-muted/60 focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/20 transition-all"
      />
      <button
        type="submit"
        disabled={submitting}
        className="flex-1 rounded-lg bg-gradient-to-r from-gradient-start to-gradient-end px-5 py-2 text-sm font-medium text-white hover:opacity-90 transition-opacity disabled:opacity-70"
      >
        {submitting ? "Subscribing…" : "Subscribe"}
      </button>
      <p role="status" className="basis-full text-sm text-muted empty:absolute">
        {status === "success" && "Check your email to confirm your subscription."}
        {status === "error" && "We couldn’t confirm your signup. Please try again."}
      </p>
    </form>
  );
}
