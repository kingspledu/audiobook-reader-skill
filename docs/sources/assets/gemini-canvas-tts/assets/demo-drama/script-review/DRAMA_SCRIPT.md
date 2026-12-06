# 음성 생성 전 대본 검수

Original production example

입력 지문: `d1961ae07c5a21bef04edf463f3e9f6c5901c140ce3936a6aa2c95aa9f48aa87`

## 배역 narrator

```json
{
  "name": "Narrator",
  "voice": "Charon",
  "persona": "Clear, restrained first-person narrator; normal voiced delivery; no whisper.",
  "speech_profile": {
    "language": "en-US",
    "accent": "Use the same General American English accent throughout this original example.",
    "intonation": "Measured, restrained phrases; preserve this identity while allowing context-specific stress.",
    "pace_baseline": "Conversational, with clear consonants; do not read the directions.",
    "pronunciation": [],
    "avoid": [
      "Unplanned accent or dialect switches.",
      "Whispering, breathy ASMR or invented nonverbal events."
    ]
  }
}
```

## 배역 friend

```json
{
  "name": "Friend",
  "voice": "Kore",
  "persona": "Warm, measured response; a distinct stable identity, without exaggerated breath.",
  "speech_profile": {
    "language": "en-US",
    "accent": "Use the same General American English accent throughout this original example.",
    "intonation": "Measured, restrained phrases; preserve this identity while allowing context-specific stress.",
    "pace_baseline": "Conversational, with clear consonants; do not read the directions.",
    "pronunciation": [],
    "avoid": [
      "Unplanned accent or dialect switches.",
      "Whispering, breathy ASMR or invented nonverbal events."
    ]
  }
}
```

## The open window

### p0001-s1 · Narrator · narration

검토 기록 있음

낭독 본문:

I stop by the window.

연기 지시 — 낭독하지 않음:

- addressee_intention: Bring the listener beside the window before the reply.
- outer_inner: The physical action is calm; attention sharpens toward the street.
- pivot: Light emphasis on stop; no reversal or invented alarm.
- prosody: Begin at normal pace; give window a clear, soft falling ending.
- nonverbal: None; the authored sentence contains no laugh, cough or sigh.
- continuation: Keep the stillness through the friend's reply in this paragraph.

#### 문맥

```json
{
  "context_before": [],
  "context_after": [
    {
      "sentence_id": "p0001-s2",
      "paragraph_id": "p0001",
      "chapter": 1,
      "speaker": "Friend",
      "cast_id": "friend",
      "kind": "dialogue",
      "text": "The street is quiet."
    }
  ]
}
```

#### 행동 묘사 연결

```json
[]
```

#### 검토 근거

```json
{
  "attribution": "confirmed",
  "classification": "confirmed",
  "performance": "confirmed",
  "speaker_pass": "confirmed",
  "cue_pass": "confirmed",
  "continuity_pass": "confirmed",
  "evidence": "Original three-sentence fixture authored for this package: the first-person observer narrates, the friend replies, then the observer thinks. No external source is being attributed.",
  "sentence_boundary_evidence": "One complete first-person sentence ending at the period."
}
```

### p0001-s2 · Friend · dialogue

검토 기록 있음

낭독 본문:

The street is quiet.

연기 지시 — 낭독하지 않음:

- addressee_intention: Direct the observer's attention toward the street.
- outer_inner: Reassuring on the surface, curious about the unexpected stillness.
- pivot: Settle onto quiet with one light emphasis, without making it threatening.
- prosody: Normal speech volume; slightly slow the final word and finish clearly.
- nonverbal: None; do not add an audible sigh, laugh or breath effect.
- continuation: Allow the paragraph boundary to remain before the private thought.

#### 문맥

```json
{
  "context_before": [
    {
      "sentence_id": "p0001-s1",
      "paragraph_id": "p0001",
      "chapter": 1,
      "speaker": "Narrator",
      "cast_id": "narrator",
      "kind": "narration",
      "text": "I stop by the window."
    }
  ],
  "context_after": [
    {
      "sentence_id": "p0002-s1",
      "paragraph_id": "p0002",
      "chapter": 1,
      "speaker": "Narrator",
      "cast_id": "narrator",
      "kind": "monologue",
      "text": "I will wait here."
    }
  ]
}
```

#### 행동 묘사 연결

```json
[]
```

#### 검토 근거

```json
{
  "attribution": "confirmed",
  "classification": "confirmed",
  "performance": "confirmed",
  "speaker_pass": "confirmed",
  "cue_pass": "confirmed",
  "continuity_pass": "confirmed",
  "evidence": "The fixture's author explicitly assigns this utterance to the friend, replying to the observer; stable Kore voice.",
  "sentence_boundary_evidence": "One declarative sentence; a single final period."
}
```

### p0002-s1 · Narrator · monologue

검토 기록 있음

낭독 본문:

I will wait here.

연기 지시 — 낭독하지 않음:

- addressee_intention: Decide privately to stay, rather than address the friend.
- outer_inner: Outwardly still; inwardly the small decision becomes settled.
- pivot: Give will a small firm accent; let here resolve the thought.
- prosody: Quiet normal voicing, no whisper or breathiness; articulate the last word.
- nonverbal: None; restraint supplies the contrast, without an invented sigh.
- continuation: Close the thought with a short natural silence, no extra spoken words.

#### 문맥

```json
{
  "context_before": [
    {
      "sentence_id": "p0001-s1",
      "paragraph_id": "p0001",
      "chapter": 1,
      "speaker": "Narrator",
      "cast_id": "narrator",
      "kind": "narration",
      "text": "I stop by the window."
    },
    {
      "sentence_id": "p0001-s2",
      "paragraph_id": "p0001",
      "chapter": 1,
      "speaker": "Friend",
      "cast_id": "friend",
      "kind": "dialogue",
      "text": "The street is quiet."
    }
  ],
  "context_after": []
}
```

#### 행동 묘사 연결

```json
[
  {
    "source_sentence_id": "p0001-s1",
    "target_sentence_id": "p0002-s1",
    "applies_to_cast_id": "narrator",
    "cue_text": "stop by the window",
    "instruction": "Retain the physical stillness of the earlier stop while deciding to stay; add no sigh."
  }
]
```

#### 검토 근거

```json
{
  "attribution": "confirmed",
  "classification": "confirmed",
  "performance": "confirmed",
  "speaker_pass": "confirmed",
  "cue_pass": "confirmed",
  "continuity_pass": "confirmed",
  "evidence": "The fixture's author defines a private thought by the original first-person observer; retain the narration's Charon voice and apply monologue-only postprocessing.",
  "sentence_boundary_evidence": "One complete sentence ending in a period."
}
```

