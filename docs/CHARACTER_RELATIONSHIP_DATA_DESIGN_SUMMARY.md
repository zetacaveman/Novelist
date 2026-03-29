# Character And Relationship Data Design Summary

> Archived note: this design is no longer part of the Novelist v0.2 runtime.
> Keep this file as reference for the separate future character/relationship
> project.

This note captures the earlier character-memory and relationship-memory design
so it can be moved into a separate project later.

It also records why Novelist v0.2 does not need to keep this full design in the
main generation pipeline.

## Why This Can Be Removed From Novelist v0.2

The v0.2 direction is:

- keep user input simple
- generate a book outline
- generate chapter outlines
- write chapters one by one
- keep only lightweight between-chapter continuity inside Novelist
- support local chapter rewrites

The v0.2 checklist explicitly avoids:

- heavy RAG
- graph database
- full world-state database
- multi-agent orchestration
- complex platform features

So the full character canon / relationship-memory design is not required for
Novelist v0.2 itself.

For v0.2, the main pipeline only needs lightweight operational continuity such as:

- `src/data/open_loops.json`
- `intermediate/chapter_transitions.json`

That is enough to support chapter-by-chapter drafting without committing the
project to a bigger memory platform.

## What The Earlier Character Design Was

The earlier design treated a character as a canonical entity with:

- a tiny always-on core
- optional profile modules added only when justified
- conservative updates over time
- JSON import/export for reuse across runs or volumes

### Core Principles

- Character canon should stay separate from plot-role analysis.
- Most characters should remain sparse.
- Richer data should exist only for recurring or important characters.
- Automatic updates should be additive and conservative.
- Ambiguity should be surfaced, not silently guessed.

### Main Entity: `Character`

The canonical character record had this shape:

```json
{
  "id": "stable-character-id",
  "profile_depth": "core | standard | expanded",
  "core": {
    "canonical_name": "Lyra Vey",
    "aliases": ["Lady Vey"],
    "salient_concept": "ruthless court mathematician hiding fear",
    "stable_tendencies": ["controlled", "suspicious", "precise"]
  },
  "identity": {
    "age_band": "adult",
    "gender": "female",
    "origin": "river provinces",
    "culture": "imperial scholar caste",
    "species": "human"
  },
  "background": {
    "family_context": "born to a debt-burdened scholar family",
    "upbringing": "raised under performance pressure",
    "training": ["state mathematics", "court protocol"],
    "formative_events": ["survived a purge of junior officials"]
  },
  "motivation": {
    "drives": ["survival", "status", "control"],
    "reward_profile": ["recognition", "predictability"],
    "stress_profile": ["public chaos", "betrayal"]
  },
  "capabilities": {
    "cognitive": ["pattern analysis"],
    "social": ["cold persuasion"],
    "physical": [],
    "practical": ["ledger fraud detection"]
  },
  "conditions": {
    "persistent_conditions": [],
    "vulnerabilities": ["panic around open water"]
  },
  "social": {
    "class_status": "elite",
    "rank": "advisor",
    "faction": "inner court",
    "occupation": "mathematician",
    "obligations": ["serve the regent"],
    "reputation": ["unsettlingly accurate"]
  },
  "appearance": {
    "summary": "severe, elegant, sleepless",
    "distinguishing_features": ["silver ink stains"]
  },
  "system_stats": null,
  "metadata": {},
  "created_at": "ISO timestamp",
  "updated_at": "ISO timestamp"
}
```

### Always-On Core

Every character was supposed to have:

- `canonical_name`
- `aliases`
- `salient_concept`
- `stable_tendencies`

This core was the cheap retrieval surface for prompting and continuity.

### Optional Modules

These modules were intentionally optional:

- `identity`
- `background`
- `motivation`
- `capabilities`
- `conditions`
- `social`
- `appearance`
- `system_stats`

The design goal was to avoid forcing biography-like complexity onto every minor
character.

### Profile Depth

`profile_depth` represented modeling budget, not narrative importance:

- `core`
- `standard`
- `expanded`

This answered: how much canonical detail should be maintained for this
character?

### Supporting Objects Around Character Canon

The earlier workflow also defined:

- `CharacterCandidate`
  A sparse discovery result extracted from text.
- `CharacterUpdateCandidate`
  A conservative additive patch for an already-known character.
- `CharacterResolution`
  Entity-resolution result with decision: `create`, `update`, or `ambiguous`.
- `VolumePreparationEntry`
  Optional volume-scoped hints such as known IDs, aliases, protagonist flag,
  viewpoint flag, and volume salience.
- `VolumePreparation`
  Container for the set of important expected characters in the current run.

### Workflow Idea

The intended character workflow was:

1. import existing character canon
2. optionally load volume preparation hints
3. extract sparse character candidates from text
4. resolve candidates against known canon
5. create new characters or conservatively update recurring ones
6. export updated JSON snapshots and ambiguity reports

This was already partially implemented in the old `src/characters/` module.

## What The Earlier Relationship Design Was

The important point is: relationship design was planned, but not actually
implemented as a first-class persisted model in this repo.

The earlier design direction was:

- relationships should not be stored inside `Character` as ad hoc free-text
- pairwise relationship facts should live in a separate layer
- that layer would likely become graph-like later
- extraction of relationships should be separate from extraction of characters

The extractor guidance already reflected this rule:

- do not turn pairwise relationships into character fields

So the intended architecture was:

- `Character` for person canon
- `Relationship` for edges between canonical characters
- optional future world-memory/faction-memory alongside them

### Intended Relationship Entity Shape

A clean future relationship object would likely look like this:

```json
{
  "relationship_id": "rel_lyra_regent",
  "from_character_id": "char_lyra",
  "to_character_id": "char_regent",
  "relationship_type": "advisor_to",
  "status": "active",
  "directionality": "directed",
  "summary": "Lyra advises the Regent but does not trust him.",
  "intensity": 0.72,
  "visibility": "private",
  "since_reference": "volume_01_chapter_02",
  "last_confirmed_reference": "volume_01_chapter_07",
  "evidence": [
    "chapter_02 audience scene",
    "chapter_07 argument"
  ],
  "metadata": {}
}
```

### Likely Supporting Relationship Objects

If moved into a separate project, the relationship layer would probably want:

- `RelationshipCandidate`
  Extracted pairwise relation proposal from text.
- `RelationshipResolution`
  Endpoint resolution from names to canonical character IDs.
- `Relationship`
  Canonical persisted edge between two characters.
- `RelationshipChange`
  Optional event/history layer for changes over time.

### Relationship Types That Were Probably Intended

A future separate system would likely classify relations such as:

- family
- romantic
- friendship
- rivalry
- loyalty
- command hierarchy
- mentorship
- alliance
- factional alignment
- hostility

But this repo never finalized a strict ontology for that.

## Boundary Between The Two Systems

If this moves to a separate project, the clean boundary is:

Novelist should provide:

- raw draft text
- optional chapter outlines
- optional lightweight state summaries
- optional imported IDs or names when available

The separate memory project should own:

- canonical character storage
- relationship storage
- candidate extraction
- resolution / deduplication
- update policy
- ambiguity reporting
- import/export

That keeps Novelist small and lets the memory system evolve independently.

## Recommended Minimal Interface For A Separate Project

If split out, the external project could expose something like:

### Inputs

- novel text or chapter text
- existing `characters.json`
- existing `relationships.json`
- optional preparation hints

### Outputs

- updated `characters.json`
- updated `relationships.json`
- `ambiguous_character_resolutions.json`
- `ambiguous_relationship_resolutions.json`
- optional `discovered_character_candidates.json`
- optional `discovered_relationship_candidates.json`

## Practical Conclusion

The earlier work produced a serious character-canon design, but the
relationship layer was still mostly architectural intent rather than completed
schema and workflow.

That is exactly why it is reasonable to remove this full design from Novelist
v0.2:

- Novelist v0.2 only needs lightweight chapter-drafting memory
- the full canon/relationship system is a separate concern
- splitting it into another project is cleaner than forcing it into the v0.2
  drafting pipeline
