# Signal Scout

![Status: alpha](https://img.shields.io/badge/status-alpha-205782)

Turn two weeks of public research metadata into a linked weekly brief with transparent counts.

![Actual CLI output for the offline synthetic comparison](docs/demo.png)

## The problem

A busy week in a feed is not necessarily a change in a field. Signal Scout compares adjacent seven-day windows, merges duplicate titles and DOIs, and shows the links behind its trend counts.

## Features

Configure a topic and keyword clusters in YAML. Collect bounded arXiv and OpenAlex metadata plus matching NASA news-release RSS headlines. Get source links, growing clusters, emerging title terms and low-frequency leads in Markdown and HTML. A weekly GitHub Actions job uploads both formats; optional email requires deliberate configuration.

## Quickstart

With Git and [uv](https://docs.astral.sh/uv/):

```sh
git clone https://github.com/bhav1212/signal-scout.git
cd signal-scout
uv run --locked signal-scout --example --end 2030-01-14 --out .work
```

Open `.work/example-2030-01-14.html`. Example records are invented and never substituted for live results. For a live run use `uv run --locked signal-scout --config config/topic.yml`. Results are dated in `.work`.

## Configuration and source terms

Edit [`config/topic.yml`](config/topic.yml). Each title goes to the cluster with the most exact keyword/phrase matches; ties use a deterministic label order. An increase is a change in retrieved counts, not a claim of field-wide significance. Bounded results, source overlap and RSS retention limit coverage.

Only public metadata and links are collected. No employer feeds, private research, article scraping or full-text redistribution. [arXiv API terms](https://info.arxiv.org/help/api/tou.html) apply; one serialized request per run with at least three seconds between requests sharing the same state directory. [OpenAlex](https://help.openalex.org/api/authentication/) allows limited anonymous queries; an optional own key belongs in `.env`. The [NASA news feed](https://www.nasa.gov/news-release/feed/) is checked against robots.txt. Acknowledge NASA; no copying articles or imagery and no implied endorsement. A provider failure fails the live run rather than publishing a misleading partial count.

The weekly workflow uses UTC and does not send mail or commit changes. To email from your own machine, set the SMTP variables in `.env.example` in a private `.env`, then add `--email`; confirm your mail provider's terms and costs. The quickstart needs no model or key.

## Architecture

```mermaid
flowchart LR
  Schedule --> Config[YAML topic]
  Config --> Sources[Public metadata adapters]
  Sources --> Merge[Deduplicate and cluster]
  Merge --> Compare[Adjacent weeks]
  Compare --> Brief[Markdown / HTML]
  Brief -->|opt in| Email
```

## Roadmap

Longer history, configurable source-specific coverage summaries, and an EPO OPS adapter after reviewing subscription terms. No patent collector or embedding model is currently included.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Use synthetic or clearly licensed fixtures.

## License

[MIT](LICENSE) for code. Upstream data retains its own terms.
