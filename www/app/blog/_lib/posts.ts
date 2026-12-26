// Author and date facts for the posts hosted on this site, in one place so the
// visible byline and the BlogPosting markup can never drift apart.

export type Author = {
  name: string;
  url?: string;
  sameAs: string[];
};

export const AUTHORS: Record<string, Author> = {
  "Sam Liu": {
    name: "Sam Liu",
    url: "https://samzliu.substack.com",
    sameAs: ["https://x.com/samzliu", "https://samzliu.substack.com"],
  },
  "Henry Dowling": {
    name: "Henry Dowling",
    url: "https://henrydowling.com",
    sameAs: ["https://x.com/henrytdowling", "https://henrydowling.com"],
  },
  "Coleman DuPlessie": {
    name: "Coleman DuPlessie",
    sameAs: [],
  },
  "Priyadarshan Narayanasamy": {
    name: "Priyadarshan Narayanasamy",
    sameAs: [],
  },
};

export type Post = {
  slug: string;
  headline: string;
  description: string;
  author: Author;
  coauthors?: Author[];
  // ISO 8601. Month precision where that is all the byline claims — schema.org
  // accepts it, and inventing a day would be a fact we do not have.
  datePublished: string;
  byline: string;
};

export const POSTS: Record<string, Post> = {
  "programmable-intelligence": {
    slug: "programmable-intelligence",
    headline: "Programmable Intelligence: The end of closed frontier models",
    description:
      "The real moat of closed frontier models is the cost of modifying and improving them. If intelligence becomes as easy to modify, fork, and compose as software, frontier labs face an innovator's dilemma with no good move.",
    author: AUTHORS["Sam Liu"],
    datePublished: "2026-12-26",
    byline: "December 2026",
  },
  "state-of-the-art-beam-10m": {
    slug: "state-of-the-art-beam-10m",
    headline: "Stash: State of the Art on the BEAM 10M Benchmark",
    description:
      "Stash sets state of the art on BEAM at every scale, by +4.6 points at 10M tokens, where the grep baseline collapses. What curation costs, why cost per question grows far slower than the corpus, and why that beats putting everything in context.",
    author: AUTHORS["Coleman DuPlessie"],
    coauthors: [AUTHORS["Priyadarshan Narayanasamy"]],
    datePublished: "2026-10-12",
    byline: "October 2026",
  },
  "agent-traces-are-the-new-oil": {
    slug: "agent-traces-are-the-new-oil",
    headline: "Agent traces are the new oil",
    description:
      "Agent traces are the currency AI companies transact over, yet most enterprises deploying agents treat them as disposable logs. Why traces matter, why extracting value from them is hard, and why they are the new oil.",
    author: AUTHORS["Sam Liu"],
    datePublished: "2026-09-25",
    byline: "September 2026",
  },
  "why-memory-is-unsolved": {
    slug: "why-memory-is-unsolved",
    headline: "Why Memory Is Unsolved",
    description:
      "Most memory systems are still retrieval under the hood, and today's benchmarks mostly measure retrieval. Why perfect search is not enough, and the two problems actually holding memory back: blast radius and stability.",
    author: AUTHORS["Sam Liu"],
    datePublished: "2026-09-24",
    byline: "September 2026",
  },
  "why-no-great-consumer-ai": {
    slug: "why-no-great-consumer-ai",
    headline: "Why hasn't there been any great consumer AI (still)",
    description:
      "When models stop getting smarter, context engineering becomes the battleground. A case for the inevitable AI memory infrastructure buildout.",
    author: AUTHORS["Henry Dowling"],
    datePublished: "2025-08",
    byline: "August 2025",
  },
  "how-to-build-a-company-brain": {
    slug: "how-to-build-a-company-brain",
    headline:
      "Giving yourself superpowers: Advice on building a simple company brain",
    description:
      "An opinionated take on the right way to build a company brain — integrations, retrieval, memory, and privacy — so your AI agents can do real knowledge work.",
    author: AUTHORS["Henry Dowling"],
    datePublished: "2026-06",
    byline: "June 2026",
  },
  "three-dimensions-agent-memory-store": {
    slug: "three-dimensions-agent-memory-store",
    headline: "Three Dimensions That Matter To An Agent Memory Store",
    description:
      "An opinionated take on three key decisions memory builders need to make: retrieval, structure, and knowledge graphs.",
    author: AUTHORS["Henry Dowling"],
    datePublished: "2026-07-03",
    byline: "July 2026",
  },
  "context-gold-rush": {
    slug: "context-gold-rush",
    headline: "The context gold rush: why everyone is building the same thing",
    description:
      "Context graph, company brain, LLM wiki — a map of who is building the context layer, the patterns that have converged, and the pieces still missing before any of it reaches mass adoption.",
    author: AUTHORS["Sam Liu"],
    datePublished: "2026-07-23",
    byline: "July 2026",
  },
  "containerizing-memory": {
    slug: "containerizing-memory",
    headline:
      "Containerizing memory: the real barrier to continual learning and enterprise AI adoption",
    description:
      "The shipping container standardized freight and the world's economy followed. Agent memory has no such standard yet, and that missing consistency is why enterprise agent adoption has been mixed.",
    author: AUTHORS["Sam Liu"],
    datePublished: "2026-07-10",
    byline: "July 2026",
  },
  "open-questions-in-memory": {
    slug: "open-questions-in-memory",
    headline: "Open Questions in Memory, and Our Predictions",
    description:
      "The questions we argue about most with others building memory — labs vs startups, weight vs token space, retrieval vs blast radius, benchmarks — and where we think each one lands.",
    author: AUTHORS["Sam Liu"],
    datePublished: "2026-07-29",
    byline: "July 2026",
  },
};

const SITE = "https://www.joinstash.ai";

export function blogPostingJsonLd(post: Post) {
  return {
    "@context": "https://schema.org",
    "@type": "BlogPosting",
    headline: post.headline,
    description: post.description,
    datePublished: post.datePublished,
    mainEntityOfPage: `${SITE}/blog/${post.slug}`,
    author: [post.author, ...(post.coauthors ?? [])].map((a) => ({
      "@type": "Person",
      name: a.name,
      url: a.url,
      sameAs: a.sameAs,
    })),
    publisher: {
      "@type": "Organization",
      name: "Stash",
      url: SITE,
      logo: { "@type": "ImageObject", url: `${SITE}/logo.png` },
    },
  };
}
