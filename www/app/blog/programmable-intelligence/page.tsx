import type { Metadata } from "next";

import SiteFooter from "../../_components/SiteFooter";
import SiteHeader from "../../_components/SiteHeader";
import { POSTS, blogPostingJsonLd } from "../_lib/posts";

export const metadata: Metadata = {
  alternates: { canonical: "/blog/programmable-intelligence" },
  title: "Programmable Intelligence: The end of closed frontier models · Stash",
  description:
    "The real moat of closed frontier models is the cost of modifying and improving them. If intelligence becomes as easy to modify, fork, and compose as software, frontier labs face an innovator's dilemma with no good move.",
};

export default function ProgrammableIntelligencePage() {
  const post = POSTS["programmable-intelligence"];

  return (
    <main className="min-h-screen bg-background text-foreground">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(blogPostingJsonLd(post)) }}
      />
      <SiteHeader current="Blog" />

      <article className="mx-auto max-w-[720px] px-7 pb-24 pt-16">
        <h1 className="text-balance font-display text-[clamp(32px,4.4vw,52px)] font-medium leading-[1.06] tracking-[-0.03em] text-ink">
          Programmable Intelligence: The end of closed frontier models
        </h1>
        <p className="mt-5 text-[14px] text-muted">
          By {post.author.name} ·{" "}
          <time dateTime={post.datePublished}>{post.byline}</time>
        </p>

        <div className="prose prose-lg mt-10">
          <p>
            In 2017, Andrej Karpathy posited that{" "}
            <Lnk href="https://karpathy.medium.com/software-2-0-a64152b37c35">
              neural network weights will form the basis for a fundamentally new form of software
            </Lnk>
            . In 2023, a leaked{" "}
            <Lnk href="https://newsletter.semianalysis.com/p/google-we-have-no-moat-and-neither">
              Google memo
            </Lnk>{" "}
            argued that the pace of open-source innovation would make the moats of frontier labs
            moot.
          </p>
          <p>
            Years later, both predictions seem to have fallen flat. We still cannot work with
            models in the same way as software: training them requires expensive and finicky
            training pipelines. Frontier labs seem even more impenetrable than 3 years ago,
            cushioned by{" "}
            <Lnk href="https://www.torchcapital.vc/blogs/the-frontier-labs-are-subsidizing-your-life">
              massive spending
            </Lnk>{" "}
            and{" "}
            <Lnk href="https://www.fastcompany.com/91609703/the-big-ai-labs-safety-push-could-come-with-a-competitive-advantage">
              potential regulatory capture
            </Lnk>
            .
          </p>
          <p>
            However, those predictions may just have been too early. Rikiya Takehi&rsquo;s viral{" "}
            <Lnk href="https://rikiyat.github.io/blog/weight-space-programming/">
              <em>Sparks of Weight-Space Programming</em>
            </Lnk>{" "}
            offers a tantalizing glimpse of what could be: the ability for models to edit other
            models&rsquo; weights directly like code.
          </p>
          <p>
            Beyond the hype and details of this specific project, there is a bigger picture most
            people are missing. The real moat of closed frontier models is in the cost of
            modifying and improving them. If intelligence is as easy to modify, fork, and compose
            as traditional software, the economics of model development will fundamentally change.
            In such a world, speed of experimentation is king and concentrated capital would give
            way to decentralized innovation.
          </p>
          <p>
            We call this vision Programmable Intelligence. Taken to the extreme, it has the
            potential to spell the end of frontier labs and the dominance of their closed-weight
            models.
          </p>

          <h2>The rebels are losing</h2>
          <p>
            The term &ldquo;
            <Lnk href="https://www.usv.com/writing/the-rebel-alliance-2">Rebel Alliance</Lnk>
            &rdquo; refers to an emerging agentic ecosystem that bypasses the vertical integration
            of OpenAI and Anthropic. Underpinning this stack lies open weight models which offer
            better cost performance and customizability compared to frontier models. For the
            hardest tasks, however, open weight models{" "}
            <Lnk href="https://epoch.ai/data-insights/open-closed-eci-gap">
              lag behind frontier model performance by ~4 months
            </Lnk>
            . Even if that gap could shrink, it is also unclear how open weight models could ever
            surpass frontier ones. Many of these models improve by{" "}
            <Lnk href="https://www.idc.com/resource-center/blog/in-defense-of-open-models-kimi-k3-distillation-and-the-future-of-intelligence/">
              distilling frontier models
            </Lnk>
            , so they depend on ever improving frontier models to pull them along.
          </p>
          <p>
            There are structural reasons as well: companies building open weight models cannot
            invest as many resources into data and compute as a frontier lab because a business
            model built around open weight models cannot justify the capex required. The billions
            labs are pouring into their models can only make sense in a world where their margins
            can pay back the expenditure. For an open weight model, this is simply untenable. Open
            weight models are also typically served on third party inference providers. This is
            one of their advantages when deploying on-prem to enterprises but also presents a
            tricky problem for labs building open weight models: how do you get access to
            on-policy agent traces to improve the model? Frontier labs can simply leverage user
            traces where their data policies allow them to. Moonshot, Reflection, and the like do
            not have that luxury.
          </p>
          <p>
            Thus, even diehard proponents of the rebel alliance tend to concede that frontier labs
            have a monopoly on the path to super intelligence. Open weight models, instead, are
            relegated to the use-cases where intelligence requirements are lower and cost concerns
            demand cheaper alternatives. Or where ideological principles are willing to pay for
            the cost of worse intelligence. While there are tasks that fall into these categories,
            the bulk of use-cases demand the{" "}
            <Lnk href="https://www.trajectory.ai/field-notes/continual-learning-cheap-enough-to-meter">
              best intelligence available
            </Lnk>
            . Open models cannot win if they cannot perform on the frontier.
          </p>
          <p>
            But the capitulation of the frontier to (the ironically named) OpenAI, Anthropic, and
            a handful of other companies would be a tragedy. Not just because of the lofty
            philosophical idealism of open source, but also because of the real risks around
            concentrating power in the hands of a few powerful companies and the individuals that
            lead them. Cutting edge science will continue using the best intelligence available to
            them and letting frontier labs have a monopoly on science is harmful to society at
            large. They&rsquo;ve already proven themselves willing to{" "}
            <Lnk href="https://authorsguild.org/news/court-grants-final-approval-anthropic-copyright-settlement/">
              violate established laws around intellectual property
            </Lnk>{" "}
            and long held{" "}
            <Lnk href="https://www.science.org/content/article/how-ai-math-breakthrough-ignited-controversy">
              norms in science
            </Lnk>
            . At its best, science is an open process where ideas are debated and held for public
            scrutiny. Increasingly, the labs are{" "}
            <Lnk href="https://www.theverge.com/ai-artificial-intelligence/1019921/openai-breakthrough-math-computer-science-physics">
              hoarding discoveries
            </Lnk>{" "}
            for themselves and as more science is done by AI, this has the potential to snowball.
            High stakes tasks also deserve the best intelligence available, and letting just a few
            companies control the models used in such scenarios hands them an enormous amount of
            power over pivotal decisions across organizations and society.
          </p>
          <p>
            What to do then? The advantages frontier labs have seem impenetrable: capital, data,
            compute, and researchers. We argue that we are approaching a transition period of
            scaling paradigms. And in that transition period, there&rsquo;s an opening for the
            rebels to win. And ironically, that opening is brought on by the frontier labs&rsquo;
            own investments into model R&amp;D.
          </p>

          <h2>The limits of existing scaling</h2>
          <p>
            Since the original GPT-3 moment, there have been only 3 additional moves that have
            gotten us to where we are today. Combined with the bitter lesson and billions in
            capital investment, we have ended up with models that can solve Millennium prize
            problems.
          </p>
          <ol>
            <li>
              <strong>
                Instruction tuning and <Lnk href="https://arxiv.org/abs/1706.03741">RLHF</Lnk>
              </strong>{" "}
              (2021-2022) - Taught models to follow instructions and produce responses people find
              useful, converting next token predictors to useful chatbots.
            </li>
            <li>
              <strong>Inference-time scaling aka reasoning</strong> (
              <Lnk href="https://arxiv.org/abs/2201.11903">2022 with COT</Lnk>,{" "}
              <Lnk href="https://openai.com/o1/">2024 for o1</Lnk>) - Enabled models to tackle
              harder problems by thinking through problems before answering. This is what created
              the shift from chatbots to agents.
            </li>
            <li>
              <strong>RLVR</strong> (<Lnk href="https://arxiv.org/abs/2506.14245">2025 onward</Lnk>)
              - When scaled, this gave models superhuman capability in any domain that we have
              good verifiers for. One of these domains happens to be coding, which is general
              enough that it is used as the substrate for a number of other tasks (e.g. HTML
              slides, programmatic tool calling, math, etc.). Human data and RL environments are
              an attempt to squeeze more juice out of this paradigm.
            </li>
          </ol>
          <p>
            Each of these picked up when the previous scaling paradigm saturated their capability
            to push model improvement even further. It&rsquo;s not trivial that we have managed to
            develop these back-to-back-to-back, and we should not assume that there&rsquo;s an
            immediate no-brainer approach after RLVR. For instance, there was{" "}
            <Lnk href="https://arxiv.org/abs/2507.11473">debate in 2022</Lnk>{" "}
            <Lnk href="https://proceedings.iclr.cc/paper_files/paper/2025/file/ead542f13a38179d1b55b88610f959a1-Paper-Conference.pdf">
              about whether CoT
            </Lnk>{" "}
            was even useful.
          </p>
          <p>
            What&rsquo;s next beyond RLVR? It may seem insane to say given the rate of progress in
            recent months, but there&rsquo;s an emerging perspective that current scaling
            paradigms are waning. This is despite the incredible results of frontier models in
            cybersecurity and on solving{" "}
            <Lnk href="https://github.com/openai/math">open math problems</Lnk>.
          </p>
          <p>
            Even with superhuman capabilities in technical domains, we still don&rsquo;t have
            &ldquo;true AGI&rdquo;. Models still perform poorly on questions involving taste. For
            most white collar jobs, they are barely on the level of a first year graduate. To
            scale to softer domains outside of coding and math, labs are spending enormous
            resources on human data and RL environments. These require a tremendous amount of hand
            crafted human effort to produce. (As a side note, this is a booming business whose
            days are surely numbered: the data companies are literally selling themselves out of a
            business and development of more sample efficient learning methods would destroy their
            topline). This is clearly not bitter lesson pilled and harkens back to the era of{" "}
            <Lnk href="https://en.wikipedia.org/wiki/Expert_system">expert systems</Lnk> in the
            1980s. And even for verifiable domains, long horizon tasks mean that one bit of
            feedback per rollout is becoming untenable as the state space grows exponentially with
            the time horizon.
          </p>
          <p>
            Today, attempts to solve these softer domains involve getting a lot of human experts
            to precisely define tasks by writing down how to perform them (i.e. skills) or what
            good looks like (i.e. human data companies selling RLEs and LLM rubrics). However,
            these softer domains have two properties that preclude these existing techniques: The
            capabilities 1) are difficult to reliably encode in token space alone and 2) must be
            learned from very few examples. For tasks such as producing powerpoints, writing
            emails in a specific tone of voice, checking assumptions behind financial models, and
            the like, it is almost impossible to fully specify a task in text alone (aka tokens).
            Anyone who has tried to cook solely by following a written recipe will know that there
            are a seemingly infinite number of decisions that can only be gained through
            experience - no matter how detailed the recipe may be. Moreover, what good looks like
            on these tasks are very specific to each individual or team. And most do not have the
            thousands of examples that are, at a minimum, required for post-training. Taken
            together, these two form the blockers to true model personalization. Despite platforms
            like Tinker and Prime Intellect democratizing access to training infrastructure,{" "}
            <Lnk href="https://vintagedata.org/blog/posts/fine-tuning-as-service">
              model customization remains a specialized discipline
            </Lnk>
            , rather than something accessible to the average developer. This is even despite the
            strong push from enterprises to &ldquo;
            <Lnk href="https://x.com/satyanadella/status/2076323181154230284">
              own their own intelligence
            </Lnk>
            &rdquo; in order to maintain their competitive edge and prevent proprietary data from
            being distilled into frontier models.
          </p>

          <h2>Making intelligence programmable</h2>
          <img
            src="/blog/scaling-regimes.webp"
            width={1600}
            height={930}
            loading="lazy"
            alt="Chart of training compute (log-scale FLOP) and model performance (Epoch Capabilities Index) from 2020 to 2027. Three transitions are marked: instruction tuning and RLHF in late 2021, inference-time scaling in 2024, and RLVR in 2025. Frontier ECI reaches 177.4 in December 2026, followed by a shaded region labelled 'Programmable intelligence?' with two dotted illustrative paths."
            className="mx-auto w-full rounded-xl border border-border-subtle"
          />
          <p className="text-[14px] italic text-muted">
            Each scaling regime picked up where the last one saturated. Source: Epoch AI, selected
            large-model training estimates and frontier ECI records, December 2026. Separate axes;
            transitions approximate; dotted paths illustrative.
          </p>
          <p>
            Thus, the next paradigm after RLVR will have to be one that can hill climb on softer
            domains, exists in weight space, and is incredibly sample efficient. It is likely this
            paradigm will be one that is unlocked by the latest frontier of model performance. It
            will be something that was not possible until recently. Otherwise, it would have
            already been adopted widely. This suggests looking for techniques that can leverage
            the massive investment labs have made into models thus far. Our thesis is that
            Programmable Intelligence fits the bill.
          </p>
          <p>
            Experimentation by researchers on Twitter has shown that weight space programming can
            solve softer domain tasks using relatively few examples by{" "}
            <Lnk href="https://arxiv.org/abs/2612.41432">writing models from scratch</Lnk>,{" "}
            <Lnk href="https://arxiv.org/abs/2611.07319">editing existing models</Lnk>, or creating{" "}
            <Lnk href="https://x.com/jxmnop/status/2129696948122943677">
              custom embedding spaces
            </Lnk>
            . These results are only possible through a combination of two advancements: 1)
            investment by frontier labs into making models better at AI research 2) innovations
            from mechanistic interpretability to understand how the weights of a model actually
            work. If scaled up, it would enable models to directly improve and program weights of
            other models or even themselves.
          </p>
          <p>
            There is a lot of excitement about using{" "}
            <Lnk href="https://metr.org/blog/2026-11-20-q4-2026-capability-update/">
              AI to accelerate
            </Lnk>{" "}
            <Lnk href="https://www.discoveryloop.com/">the pace of</Lnk>{" "}
            <Lnk href="https://sakana.ai/ai-scientist/">scientific progress</Lnk>. Mechanistic
            interpretability is the science of understanding and modifying neural networks. If you
            believe in AI for science, then you should also believe in the ability for models to
            accelerate our ability to directly modify models. Crucially, this doesn&rsquo;t
            necessarily require human interpretability in the same way that AI drug discovery
            doesn&rsquo;t necessarily require human understanding of each step in the causal
            chain. All it requires is that models get better at understanding each other and
            themselves.
          </p>
          <p>
            The key benefit is that this would make model training as easy as software engineering
            is today. This is the dream Karpathy argued for in{" "}
            <Lnk href="https://karpathy.medium.com/software-2-0-a64152b37c35">
              <em>Software 2.0</em>
            </Lnk>
            . A world where Programmable Intelligence is the norm could be as big a change as the
            shipping container ship was to global trade. Before the humble shipping container,
            loading and off loading cargo was a manual, labor intensive process that was custom
            for each ship and type of cargo. There was no interoperability between ships and
            ground transport. As a result, loading alone took up to{" "}
            <Lnk href="https://rosap.ntl.bts.gov/view/dot/18457/dot_18457_DS1.pdf">
              70% of the cost of shipping goods across an ocean
            </Lnk>
            ! The shipping container enabled true scale: modularity enabled containers to
            seamlessly swap between different modes of transport and cargo ships to scale even
            larger. The same can be true for the next phase of the bitter lesson and model
            scaling. Today, we are in the pre-container ship world. Training a model is a very
            manual, labor intensive process, and models do not cleanly plug into each other.
            Programmable Intelligence could unlock a world where models trained for specific tasks
            can easily be swapped in and out, similar to the cartridges Neo loads in &ldquo;The
            Matrix&rdquo;. Engineers could fork open-weight models and modify them as needed.
            Software already works like this: developers build on reusable packages and libraries
            instead of starting from scratch. Programmable Intelligence could turn model
            development from pseudo-witchcraft into something more similar to software
            engineering. And by doing so, unlock the next era of scaling.
          </p>
          <p>
            Recent research already hints that this is an emerging future. Weight space
            programming today (which we see as an early form of Programmable Intelligence) is
            actually a spectrum where one end lies more in the realm of traditional software
            engineering and the other more direct manipulation of neural network weights. LLMs can
            write{" "}
            <Lnk href="https://github.com/huggingface/pybot">
              python code from scratch that replicates small models
            </Lnk>{" "}
            on one end, and on the other, they{" "}
            <Lnk href="https://arxiv.org/abs/2611.09382">
              can fix algorithms in existing open weight models
            </Lnk>
            . Work by{" "}
            <Lnk href="https://labs.ramp.com/research/portal-portable-task-adaptation/">
              Ramp Labs
            </Lnk>{" "}
            and{" "}
            <Lnk href="https://hazyresearch.stanford.edu/blog/2026-11-25-platos-key">
              Hazy research
            </Lnk>{" "}
            hint at a tantalizing vision of the{" "}
            <Lnk href="https://phillipi.github.io/prh/">Platonic Representation Hypothesis</Lnk>{" "}
            where LoRAs and even experts can be swapped in and out.
          </p>
          <p>
            At the limit, this is the promise of true RSI: models improve their capabilities by
            editing themselves and in turn improve their capabilities to do so. Thus, the unlock
            goes beyond mere personalization and into the realm of RSI and frontier intelligence.
            The improvements made by one developer could become building blocks for everyone else.
            If capabilities can be composed, transferred, and improved without retraining entire
            models, then progress becomes cumulative across the ecosystem. Intelligence would
            scale through distributed experimentation rather than increasingly centralized capital
            expenditure.
          </p>
          <p>
            Ironically, this capability would be made possible by the investment of frontier labs
            themselves. Takehi&rsquo;s original weight space programming post was conducted using
            Astra. The labs are building the very intelligence that could destroy their moats. The
            next section explains how.
          </p>

          <h2>Forking the Frontier: An Innovator&rsquo;s Dilemma</h2>
          <img
            src="/blog/frontier-labs-dilemma.webp"
            width={1600}
            height={880}
            loading="lazy"
            alt="Diagram of the fork facing frontier labs (OpenAI, Anthropic, Google DeepMind, xAI / Grok, Meta / MSL). One branch, 'Stay closed', leads to 'Out-iterated by open models'. The other, 'Open the weights', leads to 'Cannibalize model margins'."
            className="mx-auto w-full rounded-xl border border-border-subtle"
          />
          <p className="text-[14px] italic text-muted">
            The fork: stay closed and get out-iterated, or open the weights and cannibalize model
            margins.
          </p>
          <p>
            Forking here refers to two things: 1) Programmable intelligence would give us the
            ability to &ldquo;fork&rdquo; models like git repositories, as discussed above. 2)
            Programmable intelligence &ldquo;forks&rdquo; frontier labs (in the Chess sense) by
            putting them in an innovator&rsquo;s dilemma from which there is no good choice. They
            can 1) try to outcompete the open weight model community with their internal teams or
            2) cannibalize their own business by focusing on the open weight models.
          </p>
          <p>
            Under (1) If current WSP techniques can scale up to frontier-size models to create
            true Programmable Intelligence, it will be hard for closed-weight models to compete
            with the flexibility and improvement rate of programmable open weight models. The
            intuition is the same reason why{" "}
            <Lnk href="https://proceedings.iclr.cc/paper_files/paper/2026/hash/0e9e708b6f48e14fd0ac29e167413f76-Abstract-Conference.html">
              prompt-optimization can sometimes outperform RL
            </Lnk>{" "}
            and why{" "}
            <Lnk href="https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-4-neon">
              Google&rsquo;s Neon outperforms Carbon
            </Lnk>{" "}
            on some benchmarks despite being a smaller model. Faster experimentation leads to
            faster improvement and better performance. A global community of hackers that are
            experimenting, improving, and sharing open weight models with each other will
            outcompete any individual company&rsquo;s dedicated research team. The blocker today
            is that it requires a ton of compute and data to improve models. Programmable
            Intelligence would take that barrier down.
          </p>
          <p>
            Under (2) Frontier labs would destroy their billions of existing capex (e.g. if they
            were to release their model weights), shrink their margins, and have to perform a hard
            org-level pivot. Because Programmable Intelligence necessarily requires access to
            model weights to perform, it would be hard for them to get into the Programmable
            Intelligence game without releasing model weights or exposing themselves to massive
            weight exfiltration risk.
          </p>
          <p>
            This matches historical patterns around areas where open source won (e.g. Linux, Git,
            programming languages, PostgreSQL, etc.): commodity infrastructure layers, users who
            are developers, and a low cost to modify. Open weight models with Programmable
            Intelligence match these criteria exactly. In contrast, closed-source has won where
            there is a heavy emphasis on user experience, vertical integration, and network
            effects.
          </p>
          <p>
            We are at the precipice of super intelligence and RSI. Programmable intelligence will
            enable open models to beat frontier labs that are concentrating power and influence.
            It is a path that does not require ideological idealism around open source to win out.
            Instead, it points to a world where the cold calculus of model performance means the
            future belongs out in the open.
          </p>
        </div>
      </article>

      <SiteFooter />
    </main>
  );
}

function Lnk({ href, children }: { href: string; children: React.ReactNode }) {
  return (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      className="text-brand underline underline-offset-4 transition hover:text-ink"
    >
      {children}
    </a>
  );
}
