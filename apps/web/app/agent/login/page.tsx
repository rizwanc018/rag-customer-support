"use client";

import { useState, type SubmitEvent } from "react";
import { useRouter } from "next/navigation";
import { supabase } from "@/lib/supabase/client";

export default function AgentLoginPage() {
    const router = useRouter();

    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);

    const handleSubmit = async (event: SubmitEvent<HTMLFormElement>) => {
        event.preventDefault();

        if (isLoading) return;

        setIsLoading(true);
        setError(null);

        try {
            const { error } = await supabase.auth.signInWithPassword({
                email: email.trim(),
                password,
            });

            if (error) {
                setError(error.message);
                return;
            }

            router.replace("/agent");
        } catch {
            setError("Unable to sign in. Please try again.");
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <main className="flex min-h-screen flex-col items-center bg-[#F8F9F9] px-4 py-12 text-[#2F3941]">
            <div className="flex items-center gap-2">
                <svg width="32" height="32" viewBox="0 0 26 26" aria-hidden="true" fill="#03363D">
                    <path d="M12 8.2v14.5H0zM12 3a6 6 0 0 1-6 6 6 6 0 0 1-6-6zm2 19.7c0-3.3 2.7-6 6-6s6 2.7 6 6zm0-8.2V0h12z" />
                </svg>
                <span className="text-2xl font-semibold tracking-tight text-[#03363D]">Support</span>
            </div>

            <h1 className="mt-8 text-[26px] font-light">Sign in to your account</h1>

            <div className="mt-6 w-full max-w-[400px] rounded-lg border border-[#D8DCDE] bg-white p-8 shadow-[0_1px_4px_rgba(0,0,0,0.08)]">
                <form onSubmit={handleSubmit} className="space-y-5">
                    <div>
                        <label htmlFor="email" className="block text-sm font-semibold">
                            Email
                        </label>

                        <input
                            id="email"
                            type="email"
                            autoComplete="email"
                            value={email}
                            onChange={(event) => setEmail(event.target.value)}
                            required
                            disabled={isLoading}
                            className="mt-1 w-full rounded border border-[#D8DCDE] px-3 py-2 text-sm outline-none transition focus:border-[#1F73B7] focus:ring-[3px] focus:ring-[#1F73B7]/25 disabled:bg-[#E9EBED]"
                        />
                    </div>

                    <div>
                        <label htmlFor="password" className="block text-sm font-semibold">
                            Password
                        </label>

                        <input
                            id="password"
                            type="password"
                            autoComplete="current-password"
                            value={password}
                            onChange={(event) => setPassword(event.target.value)}
                            required
                            disabled={isLoading}
                            className="mt-1 w-full rounded border border-[#D8DCDE] px-3 py-2 text-sm outline-none transition focus:border-[#1F73B7] focus:ring-[3px] focus:ring-[#1F73B7]/25 disabled:bg-[#E9EBED]"
                        />
                    </div>

                    {error && (
                        <p role="alert" className="text-sm text-[#CC3340]">
                            {error}
                        </p>
                    )}

                    <button
                        type="submit"
                        disabled={isLoading}
                        className="w-full rounded bg-[#03363D] px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-[#17494D] focus:outline-none focus-visible:ring-[3px] focus-visible:ring-[#1F73B7]/40 disabled:opacity-50"
                    >
                        {isLoading ? "Signing in..." : "Sign in"}
                    </button>
                </form>
            </div>

            <p className="mt-6 text-xs text-[#68737D]">Agent workspace · authorized personnel only</p>
        </main>
    );
}
