import { headline } from "../_lib/positioning";
import AppRedirectForSignedInUsers from "./AppRedirectForSignedInUsers";
import ResearchLandscape from "./ResearchLandscape";

const APP_URL = process.env.MANAGED_APP_URL || "https://app.joinstash.ai";

export default function HomePage() {
  return (
    <main className="flex min-h-screen flex-col bg-background text-foreground">
      <AppRedirectForSignedInUsers appUrl={APP_URL} />
      <div className="mx-auto w-full max-w-[680px] px-6 pb-8 pt-12 sm:pt-20">
        <header>
          <p className="mb-8 font-display text-2xl font-medium text-ink">Stash</p>
          <h1 className="text-balance font-display text-[36px] font-medium leading-[1.1] tracking-[-0.04em] text-ink sm:text-[48px]">
            {headline.lead}{" "}
            <span className="block">{headline.subject}.</span>
          </h1>
        </header>
        <section aria-labelledby="who-we-are" className="mt-9">
          <h2 id="who-we-are" className="mb-3 font-display text-[20px] font-medium text-ink">Who we are</h2>
          <p className="text-[17px] leading-[1.75]">
            We are a team of builders and researchers based in San Francisco, CA.
          </p>
        </section>
        <section aria-labelledby="contact" className="mt-8">
          <h2 id="contact" className="mb-3 font-display text-[20px] font-medium text-ink">Contact</h2>
          <p className="text-[17px] leading-[1.75]">
            Have a weight-space experiment in mind? Write to us at{" "}
            <a href="mailto:sam@joinstash.ai" className="text-brand-ink underline decoration-brand/40 underline-offset-4 hover:decoration-brand focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-brand">
              sam@joinstash.ai
            </a>.
          </p>
        </section>
      </div>
      <ResearchLandscape />
    </main>
  );
}
