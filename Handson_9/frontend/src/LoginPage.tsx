import { useState, type FormEvent } from "react";
import { Activity, ArrowRight, Eye, EyeOff, LockKeyhole } from "lucide-react";
import { useAuth } from "./AuthContext";

export function LoginPage() {
  const { login } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    try {
      await login(username.trim(), password);
    } catch {
      setError("Unable to sign in. Check your credentials and connection.");
    } finally {
      setPassword("");
      setLoading(false);
    }
  }

  return <main className="login-page">
    <div className="login-topbar"><div className="login-brand"><span className="login-brand__mark"><Activity size={21} /></span><strong>NetPulse</strong></div><span>NETWORK OPERATIONS</span></div>
    <div className="login-content">
      <div className="login-intro"><span className="login-indicator"><span /> SECURE ACCESS</span><h1>Welcome back.</h1><p>Sign in to your network operations workspace.</p></div>
      <form className="login-form" onSubmit={submit}>
        <div className="login-form__heading"><span><LockKeyhole size={18} /></span><div><h2>Sign in</h2><p>Use your NetPulse account</p></div></div>
        <label className="login-field"><span>Username</span><input autoComplete="username" required maxLength={100} value={username} onChange={(event) => setUsername(event.target.value)} /></label>
        <label className="login-field"><span>Password</span><div className="password-field"><input autoComplete="current-password" required maxLength={1024} type={showPassword ? "text" : "password"} value={password} onChange={(event) => setPassword(event.target.value)} /><button type="button" onClick={() => setShowPassword(!showPassword)} aria-label={showPassword ? "Hide password" : "Show password"} title={showPassword ? "Hide password" : "Show password"}>{showPassword ? <EyeOff size={17} /> : <Eye size={17} />}</button></div></label>
        {error && <p className="login-error" role="alert">{error}</p>}
        <button className="login-submit" type="submit" disabled={loading}>{loading ? "Signing in..." : "Sign in"}<ArrowRight size={16} /></button>
      </form>
    </div>
    <footer className="login-footer"><span>NETPULSE / DEVICE OPERATIONS</span><span>SECURE WORKSPACE</span></footer>
  </main>;
}