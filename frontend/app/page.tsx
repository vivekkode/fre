import Link from "next/link";

const features = [
  {
    title: "Probabilistic forecasts",
    body: "Gradient-boosted quantile models predict a full demand distribution per item, store, and day — not a single guess.",
  },
  {
    title: "Waste-cost-aware orders",
    body: "A newsvendor optimizer turns the forecast into the order that minimizes expected dollar loss, respecting each item's spoilage vs stockout economics.",
  },
  {
    title: "Dynamic markdowns",
    body: "At-risk inventory gets a timely, elasticity-based markdown suggestion to clear stock before it spoils.",
  },
  {
    title: "Explainable by default",
    body: "Every recommendation ships with a plain-English rationale and the critical ratio behind it — built for the frontline user.",
  },
];

export default function Home() {
  return (
    <div className="space-y-12">
      <section className="space-y-5">
        <span className="inline-block rounded-full bg-brand-100 px-3 py-1 text-xs font-medium text-brand-700">
          Prototype · synthetic data
        </span>
        <h1 className="max-w-3xl text-4xl font-bold tracking-tight sm:text-5xl">
          Stop guessing how much fresh to order.
        </h1>
        <p className="max-w-2xl text-lg text-slate-600">
          FreshCast forecasts perishable demand and converts it into the order
          that minimizes expected dollar loss — cutting both spoilage and
          stockouts in razor-thin-margin fresh departments.
        </p>
        <div className="flex gap-3">
          <Link href="/dashboard" className="btn">
            Open the dashboard
          </Link>
          <a
            href="https://github.com"
            className="rounded-lg border border-slate-300 px-4 py-2 font-medium hover:bg-slate-100"
          >
            View the code
          </a>
        </div>
      </section>

      <section className="grid gap-5 sm:grid-cols-2">
        {features.map((f) => (
          <div key={f.title} className="card">
            <h3 className="mb-1 font-semibold">{f.title}</h3>
            <p className="text-sm text-slate-600">{f.body}</p>
          </div>
        ))}
      </section>

      <section className="card">
        <h2 className="mb-2 text-lg font-semibold">How it works</h2>
        <ol className="list-decimal space-y-1 pl-5 text-sm text-slate-600">
          <li>Ingest daily sales plus promotions, price, and weather.</li>
          <li>Forecast a demand distribution (p10–p90) per item/store/day.</li>
          <li>
            Optimize the order at the item&apos;s critical ratio{" "}
            <code className="rounded bg-slate-100 px-1">Cu / (Cu + Co)</code>.
          </li>
          <li>Flag at-risk stock for markdown and capture manager overrides.</li>
        </ol>
      </section>
    </div>
  );
}
