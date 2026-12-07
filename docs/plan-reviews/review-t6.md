Reviewed revision: `865e9e8ffa2069fb17a7087fe875797ec21e33d7` — T6 full translation review. Changes to the reviewed files invalidate this review.

**Summary**

**REVISE.** Read all 201 script rows, all 10 target graphic entries, the glossary, tone guide, source notes, and scene-context index; inspected selected screenshots.

Seven required corrections follow. Replacement counts include spaces and punctuation; `\n` denotes the existing line break. All proposed dialogue replacements preserve newline count, stay within 14 cells per line, and obey scene ASCII restrictions.

No repository `AGENTS.md` was present; this report follows the supplied review contract. No files changed or validation commands executed.

**Blocking**

For each item below, **Basis:** the user’s requirement, “어색한 대사나 단어, 문장 표기가 없고 모든게 자연스러워야함.”

| ID | Current ko | Problem | Concrete replacement ko | Cells | Severity / Change together |
|---|---|---|---|---|---|
| sid 6 | `헤헤, 재밌겠다! 좋아,\n사야카, 텐구산 안내해!` | `텐구산 안내해` awkwardly treats the destination as an object. The Japanese asks Sayaka to lead him **to** Mount Tengu. | `헤헤, 재밌겠다! 사야카,\n텐구산으로 안내해!` | 14 / 10 | 필수. Change together: none. |
| sid 28 | `뭣이! 괘씸한 놈, 소생의\n무서움을 가르쳐 주겠소!` | `소생의 무서움을 가르쳐` is translationese. The threat means demonstrating how formidable he is. | `뭣이! 소생이 얼마나\n무서운지 보여 주겠소!` | 11 / 12 | 필수. Change together: none. |
| sid 71 | `그 정도 실력으로 내\n라이벌이 될 셈이었느냐.` | `ライバルのつもりか` challenges Yaiba’s **present claim to be a rival**. `될 셈이었느냐` instead asks about a past intention to become one. | `그 실력으로 내 라이벌이라\n할 수 있겠느냐.` | 14 / 9 | 필수. Change together: none. |
| sid 84 | `좋다. 내 별을\n멋대로 하게 둘 순 없지.` | `내 별을 멋대로 하다` is an incomplete, unnatural Korean construction. | `좋다. 내 별에서\n멋대로 굴게 둘 순 없지.` | 9 / 14 | 필수. Change together: none. |
| sid 177 | `네놈들은 중력 장치와\n함께 멸망해라!` | `멸망해라` is unnatural when directly ordering these individuals to perish alongside a machine. | `네놈들은 중력 장치와\n함께 사라져라!` | 11 / 8 | 필수. Change together: none. |
| sid 191 | `이럴 수가! 전설보다\n훨씬 거대하오!` | This literally compares the creature’s size with “a legend.” The Japanese means larger than its legendary description. | `이럴 수가! 전설 속\n모습보다 훨씬 거대하오!` | 11 / 13 | 필수. Change together: none. |
| gid `map_title` | `일본국보전설` | Unnecessary concatenation obscures the three words. The note asserts that spacing cannot fit, but actual Korean lettering fit is still unverified. | `일본 국보 전설` | 8 total | 필수. Change together: matching glossary entry and catalog note. Confirm pixel fit while preserving the scroll artwork. |

**Findings**

- **Nit — sid 99:** `용신의 구슬이 지닌\n참된 힘을 쓰시오.` is understandable, but `진정한 힘` is more idiomatic for latent supernatural power. Suggested: `용신의 구슬이 지닌\n진정한 힘을 쓰시오.` (**10 / 11**). **Change together:** none.

- **Nit — tone-guide contradictions:**
  - §3 says to avoid spacing dependent nouns when rewriting. Replace that instruction with `의존명사를 붙여 쓰지 말고 문장을 다시 쓴다.`
  - §8 permits `오니` only inside `검은 오니`, contradicting the glossary and sid 85’s legitimate species reference. Allow standalone species usage; retain sid 85.
  - The narration range excludes sid 162, although `야이바는...` completes the preceding narration.
  - **Change together:** these guide passages only.

- **Nit — stale metadata:** sid 195–198 notes incorrectly describe several strings as filling their entire width; sid 200 claims a leading space that is absent. The glossary’s sid 198 explanation also claims an omitted `의` that remains present. Correct the descriptions without changing the translations. **Change together:** corresponding CSV notes and glossary source text.

- **FYI — speaker evidence:** The inferred attributions are generally plausible. Sid 149–150 override the context index’s Yaiba portrait inference based on distinctive speech patterns; their actual branch portraits remain **(unverified)**. The identity behind `갈색머리 소년` in sid 2/4/5 also remains **(unverified)**.

- **FYI — graphics:** The catalog explicitly leaves some orb inscriptions unidentified. Their proposed Korean readings cannot receive unconditional source-accuracy approval yet. Preserve those uncertainty labels until the original inscriptions are confirmed. **Change together:** affected catalog and glossary entries if identification changes.

Cross-consistency: no mid-word dialogue breaks or prohibited `~` found. The sid 102 glossary concern mentioned during review was withdrawn; it is **not a finding**. D3’s known tile-budget exception remains accepted. Runtime state, cleanup, migration, and deployment checks are n/a for this translation-only review.

**Needs verification**

- Run `python3 tools/lint.py` after corrections. Expected: only the existing D3 tile-budget error. Actual output and exit status are **(unverified)**.
- Confirm `일본 국보 전설` fits the protected map-title area at the chosen graphic font size.
- Confirm unresolved orb inscriptions and sid 149–150 speaker portraits against their original scenes.
- Recheck changed rows in-game for rendering and readability. No execution verification was performed here.

RECEIPT: model=unknown effort=unknown role=review