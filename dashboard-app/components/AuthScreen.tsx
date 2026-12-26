"use client";
import { FormEvent, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/context/AuthContext";

const githubErrors: Record<string, string> = {
  account_exists: "A CacheMind account already uses this email. Sign in with your password.",
  verified_email_required: "Verify your primary email on GitHub and try again.",
  unavailable: "GitHub sign-in is unavailable.",
  failed: "GitHub sign-in could not be completed. Try again.",
};

export default function AuthScreen({ signupMode = false }: { signupMode?: boolean }) {
  const { signup, loginWithEmail, isAuthenticated, isLoading } = useAuth();
  const router = useRouter();
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [githubEnabled, setGithubEnabled] = useState(false);

  useEffect(() => {
    const githubError = new URLSearchParams(window.location.search).get("github");
    if (githubError && Object.hasOwn(githubErrors, githubError)) setError(githubErrors[githubError]);
    const controller = new AbortController();
    fetch("/v1/auth/github/status", { cache: "no-store", signal: controller.signal })
      .then(response => response.ok ? response.json() : null)
      .then(result => setGithubEnabled(result?.enabled === true))
      .catch(() => {});
    return () => controller.abort();
  }, []);

  useEffect(() => {
    if (!isLoading && isAuthenticated) {
      router.replace("/dashboard");
    }
  }, [isAuthenticated, isLoading, router]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const password = String(form.get("password"));
    if (signupMode && password !== form.get("confirm")) { setError("Passwords do not match."); return; }
    setLoading(true); setError("");
    try {
      const email = String(form.get("email")).trim();
      const ok = signupMode ? await signup(String(form.get("name")).trim(), email, password, String(form.get("workspace")).trim()) : await loginWithEmail(email, password);
      if (ok) router.push("/dashboard"); else setError(signupMode ? "Account creation failed. Check your details and try again." : "Invalid email or password.");
    } catch (e) { setError(e instanceof Error ? e.message : "Unable to connect. Please try again."); }
    finally { setLoading(false); }
  }
  const fields = signupMode ? [{ key: "name", label: "Full name", type: "text", auto: "name" }, { key: "email", label: "Email address", type: "email", auto: "email" }, { key: "workspace", label: "Workspace name", type: "text", auto: "organization" }, { key: "password", label: "Password", type: "password", auto: "new-password" }, { key: "confirm", label: "Confirm password", type: "password", auto: "new-password" }] : [{ key: "email", label: "Email address", type: "email", auto: "email" }, { key: "password", label: "Password", type: "password", auto: "current-password" }];
  return (
    <main className="auth-layout">
      <header className="auth-header">
        <Link className="wordmark" href="/"><span className="brand-mark" aria-hidden="true">C</span>CacheMind</Link>
      </header>
      <section className="auth-form-section">
        <div className="auth-form">
          <h1>{signupMode ? "Create a workspace" : "Sign in"}</h1>
          <p>{signupMode ? "Create an account to track usage for your workspace." : "Open your workspace dashboard."}</p>
          {error && <div role="alert" className="alert-error">{error}</div>}
          {githubEnabled && (
            <a className="btn-secondary github-sign-in" href="/v1/auth/github/start">Continue with GitHub</a>
          )}
          <form onSubmit={submit}>
            {fields.map(field => (
              <div key={field.key} className="auth-field">
                <label htmlFor={field.key} className="label-caps">{field.label}</label>
                <input id={field.key} name={field.key} type={field.type} autoComplete={field.auto} required className="input-field" />
              </div>
            ))}
            <button disabled={loading} className="btn-primary" type="submit">
              {loading ? "Please wait…" : signupMode ? "Create workspace" : "Sign in"}
            </button>
          </form>
          <div className="auth-form-footer">
            <span>{signupMode ? "Already have an account?" : "New to CacheMind?"}</span>
            <Link href={signupMode ? "/login" : "/signup"}>{signupMode ? "Sign in" : "Create a workspace"}</Link>
          </div>
        </div>
      </section>
    </main>
  );
}
