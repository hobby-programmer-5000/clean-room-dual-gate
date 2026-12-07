# `clean-room-dual-gate` (v4.1, 듀얼 모드 & 범용 모델 티어)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Agent Skill](https://img.shields.io/badge/Agent_Skill-v4.1_Dual--Mode-10b981)](./skills/clean-room-dual-gate/SKILL.md)
[![Cross-Vendor Verified](https://img.shields.io/badge/Verified-Gemini_4_%2B_Claude_5.5-6366f1)](#교차-벤더-3d-멀티모달-검증-결과-glass-keyboard)
[![Co-authored with Gemini](https://img.shields.io/badge/Co--authored_with-Antigravity_%2F_Gemini-4285F4?logo=googlegemini&logoColor=white)](#contributors--역할-분담)

**[English](./README.md)** · **[한국어](./README.ko.md)**

**Google Gemini 4와 Anthropic Claude 5.5에서 모두 실측 검증된 듀얼 모드(`Usage Mode` · `API Mode`) 4단계 계층형 V-Model & Clean-Room Dual-Gate 에이전트 스킬(v4.1)**입니다. 구독형 코딩 에이전트에서 추가 API 과금 없이 쓰는 **무의존성 CLI 프로브(`Usage Mode`)**와, 종량제 자동화 벤치마크용 **멀티 프로바이더 Python 하네스(`API Mode`)**를 함께 제공합니다.

특정 벤더의 임시 코드명(`Hydrogen`/`Neon`/`Carbon`, `Haiku`/`Sonnet`/`Opus`) 대신 **범용 능력 티어(`T_FAST` / `T_BUILDER` / `T_FRONTIER`)**와 **작업 복잡도·결합도 분기(Step 0b)**를 기준으로 역할을 배정합니다. 구독 `Usage Mode`에서는 추가 API `$0`으로 `OpenAnato`, `threejs-physics-studio`, `C16`, `Glass Keyboard v4.1`을 완주했고, 종량제 `API Mode`에서는 RunPod RTX 4090 기반 1,680프레임 Blender Cycles 3D + 실녹음 오디오 파이프라인(`Glass Keyboard`)을 Claude 5.5 조합으로 **인간 코드 수정 0회(`Zero-Human`) `L1 PASS`**, API 총액 **`$20.72`**(원문 `$139.87` 대비 **`6.75×` 절감**)로 통과했습니다.

---

## 두 가지 실행 모드: `Usage Mode` vs. `API Mode`

스킬을 호출하면 **Step 0a**에서 먼저 사용자에게 **`Usage Mode`와 `API Mode` 중 어느 쪽으로 진행할지 질문**하고(프롬프트에 이미 명시된 경우 바로 진행), 선택한 모드의 전용 레퍼런스 팩만 불러옵니다.

| 실행 모드 | 추천 상황 | 핵심 작동 방식 및 가드레일 |
| :--- | :--- | :--- |
| **`Usage Mode`** *(구독 사용량 전용 · `$0` 추가 API)* | **Antigravity, Claude Code, Codex, Cursor** 등 구독형 IDE/CLI 일상 작업 (`OpenAnato`, `threejs-physics-studio`, `C16`, `Glass Keyboard v4.1`) | 호스트 네이티브 서브에이전트 티어(`T_FAST`/`T_BUILDER`/`T_FRONTIER`) 사용, 쓰기 권한 없는 **신규 격리 서브에이전트**로 Clean-Room L1 심사, 롤링 쿼터 보호를 위해 자율 L1 상한 **`Max 2–3회`**, `90초+` 렌더/빌드는 채팅 밖 독립 스크립트(`.ps1`/`.sh`)로 분리(폴링 금지), SDK 없는 로컬 CLI(`scripts/contract_lock.py`, `scripts/run_probes.py`) 실행. 상세: [references/mode-usage.md](./skills/clean-room-dual-gate/references/mode-usage.md). |
| **`API Mode`** *(종량제 SDK · 자동화 하네스)* | 무인 야간 반복 루프, 재현 가능한 `n=3` 비용·분산 벤치마크(`std_n3`, `N31-v2`, `H02-B5`), 헤드리스 RunPod GPU 파이프라인(`Glass Keyboard v3/v4/v5`) | 멀티 프로바이더 Python 하네스(`harness/claude_client.py`, `harness/gemini_client.py`)로 단계별 `model_id` 명시, 코드 수준 `isolated_session=True` + `allow_write=False`, `5m`/`1h` 프롬프트 캐싱(`91.5%+` 적중), `BudgetTracker` USD 하드캡, `Max 5–12회` 자동 복귀 루프 실행. 상세: [references/api-and-benchmark.md](./skills/clean-room-dual-gate/references/api-and-benchmark.md). |

---

## 범용 능력 티어 매핑 (Model-Agnostic Tiers)

| 범용 티어 | 역할 및 비용 특성 | 예시 매핑 (2026.12 기준) | 실측 적합 범위 및 능력 하한선 규칙 |
| :--- | :--- | :--- | :--- |
| **`T_FAST`** *(고속 / 저비용)* | 단위 코드, 중소 규모 앱, 병렬 벌크 분석 | Gemini `Hydrogen`/`Flash`, Claude `Haiku` *(경량)*, GPT-mini | `B1b` (`1–8`모듈), `B5` 배치 SQL 팬아웃, 계약 잠금 순수 Python 리팩토링(`N31-v2`). **능력 하한선 규칙:** `$0.10/M`급 초경량 모델(`T_MINI`, 예: `Haiku 5.5`)은 3D 셰이더·오디오 DSP에 투입하지 말고 Phase 2a를 `T_BUILDER`로 승격할 것. |
| **`T_BUILDER`** *(주력 조립 / 통합)* | 멀티파일 통합, CAD/3D/DSP, 단일 `T2` 구현 | Gemini `Neon`/`Pro`, Claude `Sonnet`, GPT 주력 모델 | 결합도 높은 `Tier XL` 단일 빌더(`T2`), `N31-v2` `medium` 계약 아키텍트, **복합 3D/셰이더/DSP 파이프라인의 Phase 2a+2b**. |
| **`T_FRONTIER`** *(설계 & 격리 심사관)* | 하향식 청사진, 적대적 프로브 감사, 복귀 계층 판정 | Gemini `Carbon`/`Argon`, Claude `Opus`/`Fable`, GPT-pro | **Phase 1 마스터 청사진 + SHA-256 계약 잠금**, **Phase 3 신규 컨텍스트 격리 읽기 전용 L1 Judge** + `L1/L2/L3` 복귀 계층 라우팅. |

---

## 설치 및 빠른 시작

### 1. 독립 에이전트 스킬(`v4.1`) 설치

```bash
# 방법 A: Agent Skills CLI
npx skills add hobby-programmer-5000/clean-room-dual-gate

# 방법 B: 수동 복사 (Antigravity / Claude Code / Codex / Cursor)
git clone https://github.com/hobby-programmer-5000/clean-room-dual-gate.git
# skills/clean-room-dual-gate/ 폴더를 사용하는 에이전트 스킬 경로로 복사:
#   ~/.gemini/config/skills/clean-room-dual-gate
#   ~/.agents/skills/clean-room-dual-gate
#   ~/.claude/skills/clean-room-dual-gate
```

### 2. Usage Mode 빠른 시작 (`$0` 추가 API · API SDK 설치 불필요)

```bash
# Phase 1 계약 파일 SHA-256 잠금 (Python 3.10+ 표준 라이브러리 전용)
python -X utf8 -B scripts/contract_lock.py lock MASTER_BLUEPRINT.md MODULE_CONTRACTS.json --readonly

# Phase 3 읽기 전용 Clean-Room 서브에이전트 심사 전 무결성 검증
python -X utf8 -B scripts/contract_lock.py verify

# 선택: API SDK 없이 정량 AgX 룩데브 / 3패널 음향 프로브 로컬 실행
python -X utf8 -B scripts/run_probes.py lookdev --workspace ./my_scene --json
```

### 3. API Mode 빠른 시작 (멀티 프로바이더 하네스 & 단위 테스트)

```bash
pip install -e ".[all]"
python -X utf8 -B scripts/validate_skill.py
python -X utf8 -B -m unittest discover -s tests -v
```

---

## 교차 벤더 3D 멀티모달 검증 결과 (`Glass Keyboard`, RunPod RTX 4090)

| 실행 회차 | 프로바이더 및 티어 구성 | API 비용 (캐시 적중률) | 최종 본 렌더 | 자율성 및 독립 호스트 감사 (`1080×1350 60fps BT.709`) |
| :--- | :--- | :---: | :---: | :--- |
| **[`@MrTacticalX`](https://x.com/MrTacticalX/status/2121671659371585638)** *([프롬프트 원문](https://x.com/MrTacticalX/status/2121675876177723500))* | Claude Fable 5.2 + 3× Opus 5.5 | **`$139.87`** | 총 `7h 02m` | 원문 기준선 (`lap_p95 41–111`). |
| **Gemini 4 `v3`** *(2-Tier)* | `Neon` + 격리 `Carbon` | **`$7.72`** (`84.75%`, `84`콜) | `64.3m` (`64 spp`) | L2 피드백 1회 후 `L1 PASS (9/8/9/9/9)`; 사후 청취에서 스펙트로그램 단독 감사의 오디오 맹점 확인. |
| **Gemini 4 `v4`** *(4단계 청취)* | `Carbon` (7곡 직접 청취) + `Hydrogen` + `Neon` + `Carbon` (`type="audio"`) | **`$28.54`** (`72.76%`, `215`콜) | `101.8m` (`64 spp`) | 오디오 `9/10` · 시즐 `9/10`(`2.65`) 자율 달성, **AgX `6/10` 정체** -> L2 시각 보정 (`mean lap_p95 19.22`). |
| **Gemini 4 `v4.1`** *(`$0` API 보정)* | `v4` 28초 진단 기반 광학·구도 보정 | **`$0.00`** | `134.2m` (`96 spp` `CRF 13`) | **28/28초 전구간** 선명도 상승 (`mean lap_p95 19.22→24.92`, `t=19.5s 5.03×`), `-16.2 LUFS / -2.5 dBTP`, **`L2 PASS`**. |
| **Claude 5.5 `v5`** *(Skill v4.0)* | `Opus 5.5` (Ph1/3) + `Haiku 5.5` (Iter 1–12, `$12.36`) -> **`Sonnet 5.5` 승격** (Iter 13–19, 인간 코드 수정 `0%`) | **`$20.72`** (**`91.54%`** 1h 캐시, `322`콜) | `76.4m` (`64 spp`) | **Zero-Human `L1 PASS` (Iter 19: `8/8/9/8/8/8`)!** AgX `6/10` 천장을 자율 돌파: **`1,680/1,680`f**, `22.98 Mbps`, **28초 평균 `lap_p95 = 41.99` (`min 24.93`, `max 80.31`)**, **`max_clip = 1.12%`**, `sizzle_d2 = 6.343`, 워터마크 대비 `18.36/18.89`, 오디오 **충돌 `0` · `-16.2 LUFS / -2.2 dBTP`** (**API 비용 `6.75×` 절감**). |

전체 코드·데이터 벤치마크(`std_n3`, `Tier XL T3 n=3`, `N31-v2`, `H02-B5`, `OpenAnato`, `threejs-physics-studio`)와 API 가드레일은 [skills/clean-room-dual-gate/references/api-and-benchmark.md](./skills/clean-room-dual-gate/references/api-and-benchmark.md)에서 확인할 수 있습니다.

---

## Contributors & 역할 분담

세부 역할 분담은 [CONTRIBUTORS.md](./CONTRIBUTORS.md)에도 정리되어 있습니다.

| 기여자 (Contributor) | 역할 및 책임 범위 |
| :--- | :--- |
| <img src="https://avatars.githubusercontent.com/u/350819703?v=4&s=24" width="20" height="20" valign="middle" /> **[@hobby-programmer-5000](https://github.com/hobby-programmer-5000)** | **프로젝트 오너 · 워크플로 아키텍트 · L2 최종 검수자.** Clean-Room Dual-Gate & 4단계 V-Model 연구 방향을 수립하고 범용 능력 티어(`T_FAST` / `T_BUILDER` / `T_FRONTIER`) 일반화를 주도했습니다. Gemini 4 + Claude 5.5 RunPod RTX 4090 교차 검증, API 예산·보안 거버넌스, L2 감성·품질 검수 및 오픈소스 최종 승인을 맡았습니다. |
| <img src="https://avatars.githubusercontent.com/u/189421977?v=4&s=24" width="20" height="20" valign="middle" /> **Antigravity / Gemini ([@gemini-code-assist-user](https://github.com/gemini-code-assist-user))** | **AI 공동 저자(Co-Author) · 하네스/검증 엔지니어.** `SKILL.md` v4.0과 3개 도메인 레퍼런스 팩을 작성했습니다. 멀티 프로바이더 하네스(`claude_client.py`, `gemini_client.py`, `probes_multimodal.py`, `sandbox.py`, `schemas.py`, `prompts_agnostic.py`, `run_multimodal_v5.py`) 구현, `n=3` 파일럿 및 RunPod 실험 실행, AgX 텔레메트리·3패널 음향 프로브·단위 테스트·CI·문서화를 맡았습니다. |

---

## 감사의 글 & 영감 (Acknowledgments & Inspiration)

이 아키텍처와 벤치마크는 두 가지 착상과 가설에서 출발했습니다.

1. **조립식 컴퓨터의 설계(생산자) vs. 조립(소비자) 비유 (아키텍처 원형):** 생산자는 완제품 청사진에서 파츠·단위 부품으로 **하향식(Top-Down) 설계**를 하고, 고객은 단위 부품에서 파츠·완제품으로 **상향식(Bottom-Up) 조립**을 합니다. 이 구조를 다중 티어 AI에 적용하고, 편향을 차단하는 신규 읽기 전용 AI 심사관(`L1 Gate`)의 1차 승인과 사람(`L2 Gate`)의 2차 승인을 더해 4단계 V-Model & Clean-Room Dual-Gate를 만들었습니다. 모델 세대가 바뀌어도 유지되도록 역할은 범용 능력 티어(`T_FAST` / `T_BUILDER` / `T_FRONTIER`)로 일반화했습니다.
2. **실전 비용·시간 효율성 검증 가설 (`@MrTacticalX` X 포스트):** 합성 코드 벤치마크 밖에서도 이 구조가 효율적인지 확인하기 위해 공개 3D 커뮤니티 쇼케이스로 직접 가설을 세웠습니다. *"우리 아키텍처가 정말 효율적이라면, 이미 명세가 주어진 해당 레퍼런스를 우리 스킬로 처음부터 구현할 때 원문(`7시간 2분 · $139.87`)보다 비용도 훨씬 적게 들고 시간도 단축되어야 한다."*
   - **"Glass Keyboard" 원문 쇼케이스 (`@MrTacticalX`):** https://x.com/MrTacticalX/status/2121671659371585638 (Claude Fable 5.2 + Opus 5.5 3개 에이전트, RTX 4090, `7시간 2분 · $139.87` API).
   - **2장 프롬프트 원문 스레드 (`@MrTacticalX`):** https://x.com/MrTacticalX/status/2121675876177723500 (Gemini 4 및 Claude 5.5 백지 통제 실험에 원문 그대로 사용. API 비용 `6.75×–18.13×` 절감 및 Claude 5.5 무개입 `L1 PASS` `$20.72` 실측).

**오픈 라이선스 에셋 및 동반 작업:**

- **미디어 에셋:** [Poly Haven](https://polyhaven.com) (CC0 스튜디오 `.exr` HDRI, [`studio_small_09`](https://polyhaven.com/a/studio_small_09) 포함), [Freesound](https://freesound.org) (CC0 기계식 스위치·유리·금속 실녹음 및 Solar01의 CC0 [*"Minimal Techno Beats 1.WAV"*](https://freesound.org/s/671819/)), [Incompetech / Kevin MacLeod](https://incompetech.com) (CC BY 4.0 후보 음원).
- **동반 기술 아티클 및 실전 이식:** Gemini `v4.1`·Claude `v5` 비교 재생 영상과 전체 실측 기록은 [기술 아티클](https://hobby-programmer-5000.github.io/articles/gemini4-multi-agent-pilots/)에 공개되어 있으며, 실전 웹앱 이식은 [open-anato](https://github.com/hobby-programmer-5000/open-anato)와 [threejs-physics-studio](https://github.com/hobby-programmer-5000/threejs-physics-studio) 저장소에서 확인할 수 있습니다.

---

## 라이선스

[MIT License](./LICENSE)에 따라 공개됩니다.
