# model-recall

**Recall notices for AI models, the way cars get recalled.**

When a model version turns out to leak data, bypass its safety filter or give dangerous answers, there is no standard way to tell everyone who shipped it. `model-recall` defines a small JSON notice format and a scanner that finds model references in your code and checks them against any number of notice feeds.

```bash
pip install git+https://github.com/devsoniclk/model-recall
model-recall validate examples/feed.json
model-recall scan . --feed examples/feed.json --fail-on high
model-recall scan . --feed https://example.org/recalls.json --model org/model@1.0
```

A notice:

```json
{"id": "LAB-2026-0001", "issued": "2026-01-15", "publisher": "lab",
 "models": ["lab/chat-7b@1.*"], "severity": "high",
 "summary": "What goes wrong", "action": "upgrade", "replacement": "lab/chat-7b@2.0"}
```

`severity`: low, moderate, high, critical. `action`: upgrade, stop-use, mitigate, monitor. Patterns are globs; a pattern without `@` covers every version. The example feed is fictional. MIT licensed, no dependencies.
