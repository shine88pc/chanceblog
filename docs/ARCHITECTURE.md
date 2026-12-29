# 풀오토 아키텍처

> 목표: 블로그 N개를 사용자 개입 없이 운영하고, 블로그를 **설정 추가만으로** 늘린다.
> 상위 규칙: [`CHARTER.md`](./CHARTER.md) · 보안: [`SECURITY_GUARDRAILS.md`](./SECURITY_GUARDRAILS.md) · 코드·검증: [`ENGINEERING_GUIDE.md`](./ENGINEERING_GUIDE.md) · 알려진 결함: [`DEFECT_REGISTER.md`](./DEFECT_REGISTER.md)

## 1. 목표 구조

```
        pipeline/blogs.json (레지스트리)  +  pipeline/profiles/*.json (콘텐츠 정책)
                               │
      GitHub Actions ─ plan(매트릭스 계산·레지스트리 검증) ─► 블로그별 job (블로그마다 concurrency 그룹)
                               │
  주제 선정 ─► 생성(LLM) ─► 게이트 ─► 게시(어댑터) ─► 기록(history) ─► (jekyll-git만) 배포 트리거
  topics.py    llm.py      gates.py    publishers/*     state.py
                               │
  관측: 워치독(문제일 때만 이슈) · 실행 요약($GITHUB_STEP_SUMMARY) · Actions 실패 메일
  제어: 레지스트리 mode(off/draft/package/auto) · PIPELINE_PAUSE(킬 스위치) · 일일 상한 · 쿨다운 · publish_flow(Chance만, direct/pr)
  수정 요청: 이슈 양식 ─► pipeline/edits(명세 범위 안에서만) ─► PR ─► 범위 검사([공통] PR 변경 범위 검사) ─► 사람이 병합
  승인 흐름(선택, Chance): 글 한 쌍(국문 단독이면 한 편) ─► 초안 브랜치 ─► 승인 PR ─► 사람이 병합 = 공개 (기본 꺼짐 — 지금 Chance 는 켜짐, §4-4)
  초안 패키지(티스토리·네이버): 게이트 통과 글 ─► GitHub 이슈 1개(라벨 초안, 공개 없음) ─► 운영자가 복사해 직접 발행 ─► 이슈 닫기
```

설계 원칙은 세 가지다. ① **설정과 코드를 분리**한다(블로그 = 레지스트리 항목). ② **게시 전 게이트는 플랫폼과 무관**하게 한곳에 둔다. ③ **플랫폼 차이는 어댑터 안에** 가둔다.

## 2. 현재 상태 (2026-10-20 검증)

| 구성 | Chance_Blog (`chance`) | Blogger 영문 (`blogger_macat`) |
|------|------------------------|---------------------------|
| 엔진 | `generator.py` — 레거시 단일 파일. Phase 3에서 `pipeline/`으로 이관 | `python -m pipeline.run --blog blogger_macat` (`blogger_generator.py`는 호환 래퍼) |
| 트리거 | `chanceblog.yml` 매시 17분·47분(KST 9·18시 슬롯을 코드가 판단), 수동 (이슈 요청은 `issue-edit.yml`이, 기존 글 이미지 교체는 수동 전용 `chance-fix-images.yml`이 따로 처리) | `blogger-en.yml`(공용 `blogger.yml`을 부름) 매일 02:00 UTC(KST 11시), 수동 |
| 주제 | 약관을 읽은 직접 RSS(NASA·Pew·Federal Reserve·EU 집행위원회 계열·캐나다 통계청·영국 정부 GOV.UK·미 FTC 보도자료·연준 FEDS Notes·미 NSF·영국 CMA 등, UN News는 보류), 신뢰 도메인 허용 목록, 72시간 이내, 출처 원문 검증(콘텐츠 출처가 feed 일 때 — facts 인 지금은 허용 목록의 ACTIVE 제공처 `noaa_swpc_json` 하나의 구조화 자료) | 프로필 시드(영문 34개) + LLM 확장, 쿨다운 60일, 금지 주제 필터(주제 후보·제목·라벨·본문, §7-1), Chance 이력과 교차 중복 방지 |
| 생성 | Gemini 모델 폴백, KR/EN 쌍(구조화 Fact 경로를 켠 뒤의 새 글은 AI 없이 만든 국문 단독 — `FACT_PATH.md`), 편집 템플릿 | Gemini 모델 폴백 + 일시 오류 재시도, 형식 엄격 파싱 |
| 게이트 | `validate_post_data`(길이·인라인 출처·머리말 검사·복구), 최종 머리말 검사(`front_matter_problems`), 제목 유사도 | `pipeline/gates.py`(파싱·HTML 정화·정책·중복), 탈락 사유를 넣어 최대 3회 재작성 |
| AI 입력 방어 | 구조화 Fact 글의 표식(`provenance: facts`)을 AI 입력에서 뺀다: 읽기(`load_posts`·`existing_titles`)의 기본값이 `for_ai=True`, 이미지 교체(`fix_images`·`repair`·`diagnose`)·그림자 실행이 같은 읽기를 쓰고, AI 입구(`call_gemini_with_fallback`)가 프롬프트에 표식 글의 글자가 있으면 모델을 부르지 않는다(§4-11). 표식 글이 없으면 이전과 같다 | 이력의 표식 항목을 `entry_titles`·`other_blog_titles` 가 건너뛰고(재작성 사유의 다른 블로그 제목) 호출 객체(`pipeline/llm.py`)가 같은 방벽을 거친다(§4-11). Blogger 글 자체에는 표식이 없다 |
| 게시 | git 커밋 → Pages 배포(`pages.yml`). 봇 커밋 뒤 `gh workflow run pages.yml`로 배포 실행. 레지스트리 `publish_flow: pr`(기본은 `direct`, Chance 는 지금 `pr`)이면 커밋 대신 초안 브랜치와 승인 PR 로 올리고 병합이 공개(§4-4) | Blogger API 어댑터(멱등 재시도, 인증 실패 구분, 초안함 업로드 `isDraft`, 쓰기 전 인증 점검 — 아래 §4·§4-1) |
| 상태 | `history.json`(문자열·객체 혼합 스키마. 승인 흐름의 항목에는 `flow`·`branch`·`paths` 필드가 더 있다 — §4-4) | `blogger_history.json`(스키마 v1, §5) |
| 관측 | Actions 로그 | 실행 요약 + 이력 status + 워치독 |
| 수정 요청(이슈) | `issue-edit.yml` + `pipeline/edits`: 이슈 양식 → 문자 그대로 교체·링크·SEO·이미지(AI는 최소 패치·검색어만) → 사후 검증 → PR. 상세 [`ISSUE_EDITS.md`](./ISSUE_EDITS.md) | 해당 없음(Blogger 글은 Blogger 관리 화면) |
| 상태(운영) | 운영 중. 단 슬롯 시각이 된 실행 13회 중 2회만 글이 나왔다(D-03: 분야 폴백·사유 기록으로 완화, 병합 뒤 관측). 이슈 수정은 `pipeline/edits`로 재구축(D-01, Actions 관측 대기) | 코드 완료(초안함 업로드 모드 포함, D-55). 영문·한글 모두 `mode: draft`(초안함에만 올리고 공개는 운영자가 직접), 게시용 시크릿 등록·인증 점검 통과, 초안 업로드 이력이 있다. 발행 정지 변수(`PIPELINE_PAUSE`)가 켜져 있는 동안은 건너뛴다 |

공통: 워치독 일 2회(`watchdog.yml`), 저장소 가드레일 CI(`guardrails.yml`), 레지스트리 검증(`python -m pipeline.registry`), PR 범위 검사(`pr-scope-check.yml`, 이슈를 참조하는 PR — AI 브랜치 `ai/claude/` 의 PR 은 건너뜀).

한글 Blogger(`blogger_kcyoon`, kcyoon.blogspot.com, 2026-10-27 등록 — 작업 D, 운영자 승인 D5·D6, T3): 일상 속 AI·디지털 도구 활용법(약 70%)과 집·살림 정리(약 30%)를 다루는 한국어 블로그다. 영문과 **같은 러너·같은 Blogger 어댑터**를 쓰고 레지스트리 값만 다르다 — 프로필 `blogger_ai_tools_ko`(§7-1), 프롬프트 `.github/editorial/BLOGGER_PROMPT_KO_AI.md`, 이력 `blogger_ko_history.json`, 초안 `_blogger_ko_drafts/`, 시크릿 `BLOGGER_KO_*` 4종(영문과 **다른 구글 계정·Cloud 프로젝트·OAuth 클라이언트**, LLM 키 `GEMINI_API_KEY`만 공유), 워크플로 `blogger-ko.yml`(매일 03:30 UTC = KST 12:30). **`mode: off`·`ads: off`·`ad_surface: false`로 등록**했고(2026-10-27), 인증 점검 통과(2026-10-28 22:01) 뒤 운영자가 이슈 #70(R-011 선택 A)으로 **`mode: draft`** 를 승인해 켰다(2026-10-28, PR #72 병합으로 적용됨) — 매일 12:30 KST 에 글 1편을 Blogger 초안함에만 올리고 공개는 운영자가 직접 한다(`auto` 는 별도 승인, 광고는 계속 `off`). 켠 순서는 [`ACTIONS_GUIDE.md`](./ACTIONS_GUIDE.md) 3-12. 인증 점검 통과 뒤 글 생성이 실제 모델로 돌아 초안 업로드가 이력에 쌓였다(초안은 운영자가 초안함에서 읽고 공개를 정한다).

**Blogger 워크플로 구조**(작업 D): `blogger.yml`은 **재사용 워크플로**(`on: workflow_call`, 이름 `[내부] Blogger 글 작성 공용(직접 실행하지 마세요)`)이고, 채널마다 얇은 래퍼 — `blogger-en.yml`(`[Blogger 영문]`)·`blogger-ko.yml`(`[Blogger 한글]`) — 가 자기 cron·수동 입력(`topic`·`dry_run`·`publish`·`auth_check`)·동시 실행 줄(`blogger-en`·`blogger-ko`)·시크릿 이름을 갖고 `with:`·`secrets:`로 값을 명시해 부른다. 정기·수동 판단(`github.event_name`·`github.event.inputs`)은 래퍼가 하고 공용 워크플로는 부르는 쪽 이벤트를 읽지 않는다. 재사용 워크플로를 부른 실행은 부른 쪽(래퍼) 파일 아래에 기록되므로 워치독·확인 필요 모음은 레지스트리 `workflow`(= 래퍼)로 '마지막 실행'을 찾는다. 래퍼가 레지스트리와 맞는지(`with.blog`·넘기는 시크릿 이름·호출 잡 권한이 정확히 `contents: write`·동시 실행 줄)는 검증기 **REG-6**이, 시크릿 전달 자리는 **WF-13**이 본다.

초안 패키지 채널(티스토리·네이버, 2026-10-27 운영자 승인 D4·D7, T3): 공식 자동 게시 수단이 없어(티스토리 오픈 API 2024-02 종료, 네이버 글쓰기 API 2020 종료) 글을 공개하지 않고 **GitHub 이슈 1개(= 초안 1건)**로 보여 주며 운영자가 복사해 직접 발행한다(§7-B). 코드(`mode: package`·`pipeline/publishers/issue_package.py`)·워크플로(`tistory.yml`·`naver.yml`)·검증·시험은 끝났다. **레지스트리에는 네이버 항목이 있다**(운영자가 2026-10-29 요청 R-024 에 주소를 주고 `mode: package` 로 켜기를 승인 — 이슈 #82: 네이버 `naver_life_tips`, 프로필 `naver_life_tips_ko`, 프롬프트 `NAVER_PROMPT.md`). **티스토리는 2026-10-30 운영자 결정(제외·격리)으로 레지스트리에 없고**(구현은 보관 브랜치 `ai/claude/tistory-naver` 에만 있다) 블로그가 없거나 모두 `mode: off` 인 정기 실행은 '대상 0개'로 초록이다. 첫 실제 초안 이슈가 복사 가능한 모양인지는 Actions·GitHub 화면에서만 확인할 수 있어 관측 대기다.

### 2-1. GitHub Actions 탭의 이름 (2026-10-27 기준)

Actions 왼쪽 목록의 이름은 **이름만 보고 어느 채널의 것인지, 자동인지 수동인지, 무엇을 하는지 짐작할 수 있게** 지었다. 맨 앞에 `[구분] `을 붙이고 뒤는 한글로 쓴다. 구분은 블로그 채널 라벨(`Chance`·`Blogger 영문`·`Blogger 한글`·`티스토리`·`네이버`)이거나, 블로그에 속하지 않는 워크플로의 `공통`(배포·검사·감시·점검), 다른 워크플로가 부르는 공용 실행의 `내부`(직접 실행하지 않는다)다. GitHub에는 워크플로를 묶는 폴더나 분류가 없고 목록이 이름순이라, 접두사가 같은 것끼리 붙어 보이게 하는 것이 구분 수단이다. 파일 이름(`*.yml`)은 그대로이고(레지스트리·워치독·문서가 파일 이름으로 가리킨다) 화면에 보이는 `name`·`run-name`만 바뀌었다 — 워크플로를 이름으로 찾는 코드는 없다(워치독·점검 모음은 파일 이름, 이름은 안내 문구와 모음 항목 제목에만 쓴다). `name`은 대괄호로 시작해 YAML에서 큰따옴표가 필요하다(`name: "[Chance] …"`). 실행 목록의 제목(`run-name`)에는 같은 접두사에 이어 정기/수동·연습 여부(이슈 처리는 이슈 번호)가 붙는다. job 이름과 단계 이름에는 접두사를 붙이지 않는다(job 이름은 PR 검사 화면의 이름이다). 블로그 워크플로의 구분은 레지스트리 `channel.label`(§3)과 같은 글자여야 한다(레지스트리 검증이 읽는다, REG-1). 새 워크플로·job의 이름도 한글로 짓고 접두사를 붙인다(검증기 **WF-11**·**WF-12**, [`ENGINEERING_GUIDE.md`](./ENGINEERING_GUIDE.md) W10). 이슈 제목 접두 `[Watchdog]`·`[운영] 확인 필요 모음`과 라벨 `watchdog`·`ops-inbox`는 이름이 아니라 식별자라 그대로다.

| 옛 이름 | 새 이름 (Actions 탭) | 파일 | 하는 일 | 자동/수동 |
|---------|----------------------|------|---------|-----------|
| Chance_Blog Full-Auto Engine | `[Chance] 글 자동 작성·게시` | `chanceblog.yml` | 뉴스 기사(콘텐츠 출처 `feed`)나 허용 목록의 구조화 자료(`facts` — AI 없이 규칙으로 조립한 국문 단독 글)를 바탕으로 Chance 글(`languages` 가 정한 언어 — 지금 국문 단독)을 만들어 검증하고 저장소에 커밋해 게시(레지스트리 `publish_flow: pr`이면 커밋 대신 초안 PR 로 올려 사람이 병합해야 공개 — 기본은 꺼짐이고 지금 Chance 는 켜짐, §4-4) | **자동**(매시 17분·47분 UTC에 실행, 게시 시각은 코드가 판단) + 수동 실행(연습이 기본). 실행 제목 `[Chance] 글 작성·게시 · 정기/수동`. 직접 게시에서 새 글을 push 한 실행의 마지막 단계 `텔레그램 알림(새 글)`이 휴대폰으로 알린다(승인 흐름은 `발행 대기` 알림이 대신한다, §4-5) |
| (`chanceblog.yml`의 `fix_images` 입력) | `[Chance] 기존 글 이미지 교체(수동)` | `chance-fix-images.yml` | 기존 글의 깨진·누락·중복 이미지만 교체(새 글은 만들지 않음). 2026-10-25에 글 작성 워크플로에서 분리. 제한 재개 잠금(§4-9)이 켜져 있으면 첫 단계 `제한 재개 잠금 확인`에서 멈춘다 | **수동 전용**(연습이 기본) |
| (신규) | `[Chance] 그림자 실행(수동, 읽기 전용)` | `chance-shadow.yml` | 실제 글을 올리지 않고 생성기를 읽기 전용 그림자 모드(`SHADOW_RUN=1`)로 돌려 후보 글과 보류 사유를 러너 임시 폴더에만 쓰고, 별도 프로세스의 측정 도구(`pipeline/quality_shadow.py` — 저장소에 있을 때만)로 잰 결과를 실행 요약(숫자만)과 아티팩트(보관 14일)로 낸다. 권한이 `contents: read` 뿐이라 저장소에 아무것도 쓰지 못하고 발행 정지(`PIPELINE_PAUSE`) 중에도 돈다([`PUBLISH_PATHS.md`](./PUBLISH_PATHS.md) §5) | **수동 전용**(정기 실행 없음) |
| Blogger Generate | `[Blogger 영문] 글 자동 작성` | `blogger-en.yml` | 영문 Blogger(`blogger_macat`)의 글을 만들고 검증해 저장소 초안 저장·Blogger 초안함 업로드·즉시 게시 중 하나로 보낸다(블로그 모드에 따름. `mode: off`면 건너뛰고 초록 + `::notice::`). 실제 작업은 공용 `blogger.yml`을 불러서 한다(아래 `[내부]` 행). 이름에 '(초안함 업로드)'가 없는 것은 `mode: auto`면 즉시 게시라 이름이 어긋나서다(독립 검증 N7) | **자동**(매일 02:00 UTC = KST 11시, 모드를 따름) + 수동 실행(입력 `publish`: `off` 저장소 파일만 · `draft` 초안함 업로드(기본) · `publish` 즉시 게시, 입력 `auth_check`(`인증 점검만 실행`, 기본 꺼짐): 글을 만들지 않고 인증만 점검 — §4-1). 실행 제목 `[Blogger 영문] 글 작성 · 정기/수동(…)`. 초안함 업로드·즉시 게시가 성공하면 러너가 휴대폰으로 알린다(§4-5) |
| (신규) | `[Blogger 한글] 글 자동 작성` | `blogger-ko.yml` | 위와 같음 — 한글 Blogger(`blogger_kcyoon`, 일상 속 AI·디지털 도구 활용법 + 집·살림)용. 시크릿은 `BLOGGER_KO_*`, 이력은 `blogger_ko_history.json`·`_blogger_ko_drafts/`. 지금 `mode: draft`(2026-10-28 운영자 승인)라 정기 실행은 글 1편을 Blogger 초안함에만 올린다(발행 정지 변수 `PIPELINE_PAUSE` 가 켜져 있는 동안은 건너뛰고, `mode: off` 로 멈추면 '대상 0개'로 초록이며 인증 점검만은 그 상태에서도 한다. `PIPELINE_PAUSE` 중에는 인증 점검도 건너뛴다) | **자동**(매일 03:30 UTC = KST 12:30, 모드를 따름) + 수동 실행(입력은 영문과 같다). 실행 제목 `[Blogger 한글] 글 작성 · 정기/수동(…)` |
| (신규) | `[내부] Blogger 글 작성 공용(직접 실행하지 마세요)` | `blogger.yml` | 위 두 워크플로가 부르는 **재사용 워크플로**(`on: workflow_call`만 있어 Run workflow 버튼도 정기 실행도 없다). 대상 계산(`pipeline.plan`)과 글 생성·이력 커밋을 한다. 입력(`blog`·`topic`·`dry_run`·`publish`·`auth_check`)과 시크릿 8개(선택: 역할 이름 `PIPELINE_SECRET_<역할>` 6 + `TELEGRAM_*` 2)를 부르는 쪽이 명시해 넘긴다 — `secrets: inherit` 금지(WF-13) | 직접 실행하지 않는다(부르는 쪽 실행 안에서만 돈다) |
| Deploy GitHub Pages | `[공통] 사이트 자동 배포` | `pages.yml` | Chance 사이트(GitHub Pages)를 빌드해 게시 | **자동**(main에 push될 때. 봇이 커밋한 뒤에는 `[Chance] 글 자동 작성·게시`·`[Chance] 기존 글 이미지 교체(수동)`가 직접 실행을 요청) + 수동 |
| Guardrails | `[공통] 저장소 규칙·테스트 자동 검사` | `guardrails.yml` | 비밀 유출·워크플로 보안 규칙·문서 불일치·광고 표면 변경 검사, 단위 테스트, `actionlint` | **자동**(어느 브랜치든 push 때 — PR 로는 돌지 않아 PR 화면에는 끝난 결과만 보인다(2026-11-04). main 이 아닌 브랜치는 검증 전에 `origin/main` 을 시험 병합해 병합 결과 트리를 검사하고 충돌하면 실패한다. 광고 표면 검사의 기준은 시험 병합 직전의 main 끝이고 못 구하면 실패한다. AI 는 병합 부탁을 보내기 전에 결과를 먼저 본다) + 수동. job 이름 `검사 (Python 3.10/3.12)` |
| Watchdog | `[공통] 발행 중단 감시·알림` | `watchdog.yml` | 글이 오래 안 올라오거나 실패가 이어지거나 글 커밋 뒤 사이트 배포가 안 되면 `[Watchdog]` 이슈로 알림(담당자 지정·@멘션, 문제일 때만, 해소되면 닫음. 승인 흐름에서 승인 대기 초안 PR 이 있으면 '글이 안 나옴'을 `DRAFT_WAITING` 경고로 낮춘다). 규칙은 §4-2 | **자동**(하루 2회, 시각은 `watchdog.yml`의 cron) + 수동. 실행 제목 `[공통] 발행 중단 감시 · 정기/수동` |
| Issue Edit | `[Chance] 이슈 수정 요청 처리(수정안 PR 만들기)` | `issue-edit.yml` | 이슈 양식으로 접수된 수정 요청을 검증해 수정안을 PR로 만든다(main에 직접 반영하지 않음) | **자동**(제어 이슈가 열릴 때) + 수동(이슈 번호 입력, 연습이 기본). 실행 제목 `[Chance] 이슈 #번호 수정 요청 처리 · …` |
| PR Scope Check | `[공통] PR 변경 범위 검사` | `pr-scope-check.yml` | 이슈를 참조하는 PR(Copilot·사람)이 요청 범위를 지켰는지 검사해 PR에 코멘트 | **자동**(PR이 열리거나 갱신될 때 — AI 브랜치 `ai/claude/` 의 PR 은 job 이 건너뜀) + 수동(PR 번호 입력) |
| Sync Issue Form | `[공통] 이슈 양식 페이지 목록 갱신` | `sync-issue-form.yml` | `pages.json`과 이슈 양식의 '대상 페이지'·'수정 항목' 드롭다운을 최신으로 갱신 | **자동**(관련 파일이 main에 push될 때) + 수동 |
| (신규) | `[공통] 확인 필요 모음` | `ops-inbox.yml` | 해야 할 일·확인할 일(워치독 알림·병합 대기 PR·실패한 워크플로·승인 대기·일시정지·Blogger 게시 설정·채널별 초안 현황)을 이슈 `[운영] 확인 필요 모음` 1개와 실행 요약에 모으고, 새로 해야 할 일이 생기면 코멘트(@멘션)로 알림. 설명: [`OPS_INBOX.md`](./OPS_INBOX.md) | **자동**(2시간 간격 예약, 매 짝수 시 40분 UTC — GitHub가 늦추거나 건너뛰어 실제로는 보통 3~6시간 간격 + 라벨 `초안`이 붙은 이슈·PR이 열리고 닫히고 라벨이 바뀔 때, 사람이 한 조작에 한함) + 수동(`연습 실행` 가능). 실행 제목 `[공통] 확인 필요 모음 갱신 · 정기/수동/이슈 변경(초안만 점검)/PR 변경(초안만 점검)`. 코멘트를 쓰는 새 해야 할 일은 같은 요약으로 휴대폰에도 알린다(§4-5) |
| (신규) | `[티스토리] 초안 패키지 만들기` | `tistory.yml` | 레지스트리의 `platform: tistory` 블로그마다 글을 만들고 검증해 **GitHub 이슈 1개(초안 패키지)**로 보여 준다. 공개하지 않는다 — 운영자가 이슈의 복사 상자(제목·HTML·태그)로 티스토리에 직접 발행하고 이슈를 닫는다. 같은 채널에 열린 `초안` 이슈가 3건 이상이면 새로 만들지 않고, 대상이 없으면(블로그가 레지스트리에 없거나 `mode: off`) 초록 + `::notice::`로 끝난다. 시크릿은 Gemini 키뿐(계정 정보 없음). 설명 §7-B·[`ACTIONS_GUIDE.md`](./ACTIONS_GUIDE.md) 6-12 | **정기 실행 없음 — 2026-11-03 운영자 결정으로 최종 중단**(전에는 매일 05:20 UTC = KST 14:20) + 수동 실행만(`연습 실행` 기본 켜짐: GitHub 호출 0회, 이슈 본문 미리보기만 실행 요약에). 실행 제목 `[티스토리] 초안 패키지 · 수동(…)` |
| (신규) | `[네이버] 초안 패키지 만들기` | `naver.yml` | 위와 같음 — 네이버 블로그용. 이슈의 '서식 있는 글'을 선택·복사해 스마트에디터에 붙여넣는다(안 되면 평문 상자). 글감은 Chance 글의 각색이 아니라 이 블로그 자체 주제다(원고 변형 복제 금지, D7). 설명 §7-B·[`ACTIONS_GUIDE.md`](./ACTIONS_GUIDE.md) 6-13 | **자동**(매일 06:20 UTC = KST 15:20) + 수동 실행(`연습 실행` 기본 켜짐). 실행 제목 `[네이버] 초안 패키지 · 정기/수동(…)` |
| (신규) | `[공통] 텔레그램 알림 시험` | `telegram-test.yml` | 시크릿 `TELEGRAM_BOT_TOKEN`·`TELEGRAM_CHAT_ID`가 등록돼 있는지 이름별 '등록됨/없음'만 요약에 쓰고, 둘 다 있으면 휴대폰에 '알림 연결 확인' 한 통을 보낸다. 실패하면 이유(토큰 틀림·채팅 ID 틀림·봇에 /start 안 함·네트워크)를 요약에 분류해 쓴다(저장소는 읽기만). 설명: `.github/editorial/TELEGRAM_SETUP.md` | **수동 전용** |
| (신규) | `[공통] AI 요청 텔레그램 알림` | `ai-request.yml` | AI 가 `ai/claude/**` 브랜치로 push 한 커밋이 **새로 더한** 요청 파일(`인수인계/요청함/R-001_….md`)의 제목·요약을 휴대폰 텔레그램으로 보낸다(한 push 에 3통까지, 버튼 `요청 열기`·`PR 열기`·`답하기`·`사용법`). 새 파일은 파이썬이 git 으로 가린다(§4-6). 저장소는 읽기만 하고 시크릿은 마지막 단계의 env 로만 쓴다 | **자동**(`ai/claude/**` 브랜치 push 마다 — 경로 필터를 쓰지 않아 새 요청 파일이 없는 push 에서도 짧게 돌고 곧바로 끝난다) |
| (신규) | `[공통] 운영자 응답 접수` | `operator-reply.yml` | 운영자가 이슈 양식(`AI 확인 요청에 답하기(대상번호)` `[답변]`·`AI 에게 새 일 맡기기(작업 요청)` `[요청]`)으로 연 이슈를 **소유자만** 접수 확인한다: 라벨 `운영자응답`·`운영자요청` 붙이기·접수 코멘트 한 번·텔레그램 `✅ 답변 접수`(§4-6). 이슈 글은 명령·로그에 넣지 않는다 | **자동**(이슈가 열릴 때 접수하고, 접수 뒤 고쳐질 때는 접수 없이 알림 한 통 — 확인 032 ①, 실행 제목 `[공통] 운영자 응답 접수 · 이슈 #번호`) |
| (신규) | `[공통] 텔레그램 수신 가져오기` | `telegram-inbox.yml` | 운영자가 텔레그램 봇에게 보낸 글(**운영자 본인 계정의 비공개 대화에서 온 것만**)을 `getUpdates` 로 읽어 공개 이슈(제목 `[텔레그램] …`, 라벨 `텔레그램수신`)로 옮기고 접수 확인 한 줄을 텔레그램으로 보낸다. **접수일 뿐 승인이 아니다**(G-S10). 한 번에 최대 5건. 시크릿은 마지막 단계의 env 로만 쓴다(§4-6-1) | **자동**(10분 간격 예약 — GitHub 가 늦춰 실제로는 수십 분~수 시간 + `ai/claude/**` 브랜치 push 마다) + 수동(휴대폰 GitHub 앱의 '지금 가져오기'). 실행 제목 `[공통] 텔레그램 수신 가져오기 · 정기/수동/요청 푸시 뒤` |
| (신규) | `[공통] 병합 부탁 PR 자동 만들기` | `auto-pr.yml` | AI 가 병합할 가지(`ai/claude/M###-…`, main 위 커밋 한 개)를 push 하면 **그 커밋의 가드레일 검사가 초록으로 끝난 뒤** 같은 제목·본문으로 PR 을 대신 만든다(운영자의 'PR 만들기' 단계를 없앰). **병합·승인·라벨·코멘트는 하지 않고**(권한 contents 읽기·pull-requests 쓰기·actions 읽기 셋뿐) `uses:`·시크릿·체크아웃이 없이 러너의 `gh` 로 GitHub API 만 부른다(§4-6-3). 검사가 빨강·취소이거나 저장소 설정 'Allow GitHub Actions to create and approve pull requests' 가 꺼져 있으면 PR 을 만들지 않고 경고만 남긴 채 성공으로 끝난다(그때는 노란 배너로 만든다) | **자동**(`ai/claude/M###-*`·`ai/claude/M####-*` 가지 push 때만 — 요청 가지 `NO-MERGE-…` 에는 돌지 않음, 검사를 최대 40분 기다림) |
| (신규) | `[공통] 병합 부탁 알림 자동 보내기` | `merge-ready-notice.yml` | 병합 부탁 PR 자동 만들기가 끝난 뒤 그 가지의 열린 PR 하나의 머리 커밋이 같고 그 커밋의 push 검사가 모두 초록이면 `[M###] 병합 부탁 — …` 알림(PR 제목 80자·본문 요점 최대 5줄·`검사: 초록`·고정 꼬리, 800자 안)을 텔레그램으로 보낸다. 병합·승인·쓰기 없음(권한 읽기 셋)·가지 코드를 받지 않음·job 둘 — 시크릿은 발송 job 의 맨 끝 단계 env 에만. 켬 상태 파일 `pipeline/auto_notice.json` 이 `off`(기본)이면 곧바로 끝나고 `dry` 는 문장을 실행 요약에만, `on` 이 발송한다(설명: §4-6-4) | **자동 — 단 꺼진 채 병합**(`workflow_run`: 병합 가지 `ai/claude/M###-*` 의 자동 PR 실행이 끝난 뒤) |
| (신규) | `[공통] 병합완료 확인 알림 자동 보내기` | `merge-confirm-notice.yml` | main 의 가드레일 검사가 끝난 커밋이 `[M###]` 병합 커밋이고 연결된 병합된 PR 이 정확히 하나이면 부모 수·트리 일치(또는 변경 파일 수·이름 집합)·main 검사 결론을 확인해 `[M###] 병합완료 확인 - 정상` 또는 `- 이상`(사유 한 줄)을 텔레그램으로 보낸다. 쓰기 없음(권한 읽기 셋)·job 둘 — 시크릿은 발송 job 의 맨 끝 단계 env 에만·켬 상태는 위와 같다(설명: §4-6-4) | **자동 — 단 꺼진 채 병합**(`workflow_run`: main 의 검사가 끝난 뒤, 이벤트 push 만) |
| (GitHub 내장) | `pages-build-deployment` | 파일 없음 | GitHub Pages가 스스로 만들어 목록에 보일 수 있는 실행. 이름을 바꿀 수 없다. **누르지 않는다**(배포는 `[공통] 사이트 자동 배포`) | GitHub 내장 |

기본 제목(커밋 메시지·PR 제목)이 더 알려 주는 `[공통] 사이트 자동 배포`·`[공통] 저장소 규칙·테스트 자동 검사`·`[공통] PR 변경 범위 검사`·`[공통] 이슈 양식 페이지 목록 갱신`은 `run-name`을 따로 두지 않았다. 정기·수동·연습은 `Run workflow` 대화상자 입력(`연습 실행` 체크)과 실행 제목으로 구분한다.

**새 워크플로를 만들면 이 표와 [`REQUEST_BRIEFING.md`](./REQUEST_BRIEFING.md)의 표에 한 줄씩(`파일`과 `이름`을 같은 줄에 백틱으로) 넣어야** `tests/test_workflow_names.py`의 `test_docs_tables_list_every_workflow_with_its_current_name`이 통과한다. 안내 문서·워크플로·이슈 양식·코드에 옛 영문 이름이 새 이름 없이 남아도(옛 이름과 새 이름이 한 줄에 같이 있는 대응표는 제외) `test_operator_docs_do_not_use_the_old_english_names`가 실패한다.

**블로그 워크플로의 `name` 줄 모양에 레지스트리가 기댄다**: 레지스트리 검증(REG-1)은 YAML 을 해석하지 않고 `blogs.json`의 `workflow` 파일에서 들여쓰기 없는 첫 `name:` 줄을 읽어, 따옴표로 감싼 값이 `"[채널 라벨] 이름"`(대괄호 뒤 공백 하나와 이름)인지 본다. 이 줄을 따옴표 없이 쓰거나 접두사·공백을 잘못 고치면 레지스트리 검증이 실패하고, 그 검증을 먼저 하는 plan 잡(`pipeline.plan`, 종료 1 — `[Blogger 영문]`·`[Blogger 한글]`·`[티스토리]`·`[네이버]` 워크플로의 대상 계산 단계)·러너(`pipeline.run`, 설정 오류 종료 2)·워치독(`scripts/watchdog.py`, 종료 1)이 레지스트리 오류로 멈춘다. 블로그 워크플로의 `name`을 고칠 때는 `blogs.json`의 `channel.label`과 함께 바꾸고 `python -m pipeline.registry`로 확인한다(검증기 WF-12 는 접두사 모양만 본다).

**수동 실행의 기본값과 정지 스위치**(2026-10-25, D-51·D-53·D-54): 무료 Gemini 한도는 프로젝트 단위로 모든 파이프라인이 한 통을 나눠 쓰므로, 점검용 수동 실행이 정기 발행의 몫을 쓰지 않게 기본값을 '연습'으로 맞췄다. `[Chance] 글 자동 작성·게시`와 `[Chance] 기존 글 이미지 교체(수동)`의 `연습 실행`(기본 켜짐)은 **가짜 AI 응답(스텁)**을 쓰고 Gemini 키를 프로세스에 넘기지 않아 호출이 0회이며, 연습에서도 실제 호출로 시험하려면 `real_ai`를 체크한다(기본 꺼짐. 실행 제목에 '실제 AI 호출'이 붙고 요약에 'AI 응답' 줄이 남는다). `[Blogger 영문] 글 자동 작성`·`[Blogger 한글] 글 자동 작성`의 `dry_run`도 기본이 켜짐(래퍼의 입력 기본값, 공용 워크플로는 부르는 쪽이 넘긴 값만 쓴다)으로 바뀌어, 체크를 풀어야 실제 Gemini로 글을 만들어 초안을 저장소에 커밋하고(Blogger에 올릴지는 `publish` 입력에 따른다) 그날 하루 상한을 쓴다. 정기 실행과, 연습을 풀고 실제로 게시하는 수동 실행은 예전처럼 항상 실제 Gemini를 부른다(Chance 는 콘텐츠 출처가 `facts` 이면 AI 를 부르지 않으므로 이 문장은 `feed` 와 Blogger 의 서술이다). 기존 글 이미지 교체는 한 번에 최대 20건(`generator.py`의 `FIX_IMAGES_MAX_PER_RUN`)만 처리하고 나머지는 다음 실행으로 넘기며 요약에 그 사실을 남긴다(연습 실행의 요약은 '교체 예정 N건 중 M건 처리 대상'). Chance의 수동 실제 실행은 게시 시각 판단과 하루 상한(`pipeline/blogs.json`의 `max_posts_per_day`)을 따지지 않는다 — 운영자가 일부러 더 게시할 수 있어 막지 않고, 오늘 이미 게시된 글이 상한 이상이면 `::warning::`과 요약 줄만 남긴다(제한 재개 잠금이 켜져 있으면 수동 실행도 하루 상한·주간 상한을 세어 닿아 있으면 만들지 않는다 — §4-9). `[Chance] 이슈 수정 요청 처리(수정안 PR 만들기)`도 이제 `PIPELINE_PAUSE`(`1`·`true`·`yes`·`on`)를 읽는다: 켜져 있으면 AI·이미지 검색을 부르지 않고 파일·PR도 만들지 않으며, 형식이 맞는 요청에는 이슈에 '일시정지 중' 코멘트만 남기고 정상 종료한다(코멘트는 변수를 지운 뒤 `연습 실행` 체크를 풀고 다시 실행하라고 안내한다 — 수동 실행은 `연습 실행`이 기본 켜짐이라 그냥 다시 실행하면 연습만 돌아 PR이 안 생긴다). 알아 둘 한계 셋: ① **연습 실행도 Unsplash 이미지 검색은 실제로 한다**(`UNSPLASH_ACCESS_KEY`는 연습에서도 넘어간다 — 콘텐츠 출처가 feed 일 때의 서술이고, facts 글은 자체 카드 이미지라 사진을 고르지 않는다). 글 작성 연습은 검색 1회 이하, 이미지 교체 연습은 문제 글마다 1~2회(한 번에 최대 20건이면 20~40회)이며 시간당 한도(코드 주석상 데모 앱 50회)를 정기 글·이슈 이미지 검색과 나눠 쓴다 — 실행 요약의 `Unsplash 남은 호출` 줄로 본다. 연습에서 Unsplash 키도 비우는 안은 운영자 결정 사항이라 동작을 바꾸지 않았다. ② 정기 실행도 하루 상한을 직접 검사하지 않고 슬롯 2개(KST 9시·18시)로만 하루 2편을 지킨다. 수동 글은 `slot=None`이라 슬롯에 잡히지 않아, 09시 슬롯 글이 있는 날 낮에 수동 실제 게시를 하면 18시 정기 실행이 또 만들어 **하루 3편**이 될 수 있다(경고는 수동 실행 시점에 이미 상한 이상일 때만 뜬다). 상한 강제는 T3 결정이었고, 제한 재개 잠금(§4-9)을 켜면 정기·수동 모두 하루 상한을 직접 센다(그 값에서는 이 일이 없다). ③ 정지 중에도 이슈 수정은 `gh label create --force` 4건과 이슈 코멘트 1건을 한다('저장소 쓰기 0'이 아니라 '파일·PR 0'). 이미지 교체의 '나머지는 다음 실행'은 사람이 `Run workflow`를 다시 눌러야 하고, 앞 20건이 영구 실패하면(검색 결과 없음 등) 뒤 글에는 차례가 오지 않는다(**굶김** — 선정 순서는 바꾸지 않았다). 교체가 전부 실패해도 요약이 `교체 0건 / 건너뜀 N건`이고 실행은 초록이다. Blogger 수동 연습의 격리는 Chance처럼 키를 빼는 방식이 아니라 `pipeline/run.py`의 `dry` 분기에 의존한다(키는 연습에도 환경에 있고, 연습이면 LLM·게시자를 만들지 않는다).

**사이트에 내보내지 않는 것**(2026-10-26 운영자 승인, D-08·SIT-03): `_config.yml`에 `exclude`(AGENTS·AI_COLLAB·CLAUDE·GEMINI·HANDLER·WORKLOG, `docs/`·`인수인계/`)를 더해 운영 문서를 사이트·사이트맵·글 내비·정적 파일로 내보내지 않고(코드·상태 파일 11항목 `generator.py`·`blogger_generator.py`·`pipeline/`·`scripts/`·`tests/`·`history.json`·`blogger_history.json`·`pages.json`·`requirements-*.txt` 3개도 같은 날 운영자 승인 "2. 추천대로"를 받아 뺐다. `README.md`는 문서라 승인 범위 밖이어서 그대로 열려 있다), `index.html`의 글 목록 영역을 Jekyll 반복문(`site.posts` 최근 24편)으로 미리 그려 JS 없이도 글 링크가 보이게 했다(JS는 미리 그린 카드를 새 목록이 준비될 때까지 두었다가 같은 글로 한 번 바꾼다). 광고 스크립트 줄·모달·방문 카운터는 그대로이고 `<head>`에는 JS 없는 방문자용 `<noscript><style>` 한 줄만 더했다. 새 맨 위 파일·폴더는 `tests/test_site_cleanup.py`의 `PUBLIC_ROOT`(내보냄)·`STATIC_EXPOSED`(일부러 그대로 열어 두는 파일 — 지금은 `README.md` 와 의존성 버전 목록 `constraints-py310.txt`·`constraints-py312.txt`)·`_config.yml`의 `exclude`(뺌) 중 한 곳에 넣어야 시험이 통과한다. 저장소에는 그대로 있다.

### 외부 소비자 계약

| 파일 | 소비자 | 규칙 |
|------|--------|------|
| `posts.json` (`/chanceblog/posts.json`) | 루트 랜딩 저장소 `shine88pc.github.io`의 `index.html`이 `fetch`로 읽는다 | 스키마·경로 변경은 T2, 사전에 루트 저장소와 함께 확인 |
| `feed.xml`, `sitemap`, 사이트 인증 파일 | 검색엔진·구독자 | 광고 표면과 같은 취급(T3) |

## 3. 레지스트리 스키마 (`pipeline/blogs.json`, v1)

최상위: `_doc`, `schema_version`(1), `shared_secrets`(여러 블로그가 함께 쓰는 시크릿 이름), `defaults`(모든 블로그가 상속), `blogs[]`, `resume_lock`(선택 — 제한 재개 잠금, 기본 꺼짐: §4-9). **이 여섯 개 말고는 최상위에 두지 못한다**(검증기 규칙 K1 — `publish_lock.KNOWN_TOP_LEVEL_KEYS` 와 시험이 못박고, 새 키는 둘을 함께 고쳐 더한다. `resume_lock` 오타와 최상위 밖(어느 깊이든)의 위치 오류는 K1·K2).

| 필드 | 설명 / 제약 |
|------|-------------|
| `key` | 고유 식별자 `^[a-z][a-z0-9_]{1,30}$` |
| `name`, `role`, `url`, `languages` | 표시·문서용(`jekyll-git` 의 `languages` 는 예외 — 아래 행). `url`은 `https://` |
| `languages` (`jekyll-git`, 지금은 Chance) | 만드는 글의 언어: `["ko","en"]` 국문·영문 한 쌍(기본 — 값이 없을 때의 동작) · `["ko"]` 국문 글 하나(영문은 생성·검증·게시하지 않는다, §4-1-1). 순서는 가리지 않는다(`["en","ko"]` 도 같은 뜻 — 제한 재개 잠금 L6 과 같은 집합). 값 검증의 단일 정의처는 `quality_gate.normalize_languages` 한 함수(레지스트리 검증기·`chance_settings`·Gate 설정이 모두 쓴다). 이 밖의 값은 검증 오류다. **`["ko"]` 로 바꾸는 것은 T3**(게시 방식) |
| `platform` | `jekyll-git` · `blogger` · `tistory` · `naver`(둘은 초안 패키지 전용 — §7-B-2). 게시 어댑터가 있는 새 플랫폼은 §7.B |
| `channel` | **필수.** `{"key": "<영문 식별자>", "label": "<채널 라벨>"}` — 항목에 직접 적는다(`defaults`에서 물려받지 않는다). `label`은 `Chance`·`Blogger 영문`·`Blogger 한글`·`티스토리`·`네이버` 중 하나(`registry.CHANNEL_LABELS`, 채널을 나누기 전의 라벨 `Blogger`는 없앴다)이고, **그 블로그 `workflow` 파일의 `name`이 `"[label] …"`로 시작해야 한다**(§2-1. 대괄호로 시작하는 값이라 큰따옴표가 필요하다). `label`·`key`는 블로그끼리 겹칠 수 없다(채널 = 블로그 하나). `공통`·`내부`는 블로그에 속하지 않는 워크플로의 구분이라 여기에 쓰지 않는다. 검증: 레지스트리 검증(REG-1 — `python -m pipeline.registry`·`pipeline.plan`·`pipeline.run`이 같은 규칙을 읽는다). 그래서 **한 워크플로 파일을 채널이 다른 블로그 둘이 나눠 쓸 수 없다** — 채널마다 이름이 다른 워크플로가 필요하다(Blogger 는 채널별 래퍼 `blogger-en.yml`·`blogger-ko.yml`이 공용 `blogger.yml`을 부르고, 래퍼가 레지스트리와 맞는지는 REG-6, §7-A). `tistory`·`naver` platform 블로그의 라벨은 각각 `티스토리`·`네이버`여야 한다(초안 이슈의 라벨 `채널:<라벨>`이 이 값으로 만들어진다) |
| `mode` | `off` 중지 · `package` 초안 패키지(`tistory`·`naver` 전용이고 이 두 platform 은 `off`·`package` 만 쓴다) — 글을 만들어 GitHub 이슈 1개(라벨 `초안`)로 보여 줄 뿐 공개하지 않는다(`package_issued`, §4-1·§7-B-2) · `draft` 초안 — Blogger는 게시용 시크릿 4종(`blog_id`·`client_id`·`client_secret`·`refresh_token`)이 **모두** 있으면 글을 Blogger **초안함에 업로드**하고(`draft_uploaded`, 공개되지 않음 — 운영자가 Blogger 화면에서 확인한 뒤 직접 게시), **하나도** 없으면 저장소 파일에만 저장하며(`draft`, 오류 아님), **일부만** 있으면 설정 오류(종료 2) · `auto` 자동 게시. **`auto` 전환은 T3** |
| `publish_flow` | (선택, `jekyll-git`만, 지금은 Chance) 글을 만든 뒤 공개되는 방식. `direct` 만들자마자 main 에 커밋해 게시(기본 — 필드가 없어도 같다, 옛 동작) · `pr` 초안 브랜치와 승인 PR 로 올리고 **사람이 병합해야 공개**(`mode`는 `auto`여야 한다. §4-4). 값이 틀리거나 읽지 못하면 직접 게시로 떨어지지 않고 멈춘다. **`pr`로 바꾸는 것은 T3**(게시 방식) |
| `quality_gate` | (선택, `jekyll-git`만, 지금은 Chance) 신규 글 최소 품질 Gate. `off`(기본 — 필드가 없어도 같다, 이전과 출력이 같다) · `hold`(후보 글이 규칙 8가지에 걸리면 버리고 다음 후보로, §4-1-1). 값이 틀리거나 읽지 못하면 약한 설정으로 떨어지지 않고 멈춘다. **`hold` 로 바꾸는 것은 T3**(게시 기준) |
| `workflow`, `entrypoint`, `prompt` | 저장소에 존재하는 파일. `workflow`의 cron 목록에 `schedule.cron`이 들어 있어야 한다(검증기 REG-2, Chance는 17분·47분 두 틱이고 레지스트리에는 17분이 대표값). 초안 패키지 블로그의 `entrypoint`는 `pipeline/run.py`다(별도 생성기 파일이 없다) |
| `profile` | `pipeline/profiles/<이름>.json`. `blogger`·`tistory`·`naver` 플랫폼은 필수. 글 언어 검사는 `languages`(표시·문서용)가 아니라 프로필의 `language`(`ko`·`en`)가 정한다. 필드와 가드레일은 §7-1 |
| `state.history`, `state.content_dir` | 이력 파일, 산출물 폴더(저장소 상대 경로, `..` 금지) |
| `schedule.cron` | 워크플로 cron 목록 중 하나(대표값). `slots_kst`는 참고 |
| `limits.max_posts_per_day` | 1–24. 하루 상한(KST 날짜 기준). 수동 `--topic`은 우회. **Chance 는 정기 실행의 슬롯 수(KST 9·18시)가 하루 편수를 정하고 이 값은 수동 실행의 경고에만 쓰인다**(D-54) — 제한 재개 잠금이 켜지면 정기·수동 모두에 코드로 강제하고 값은 1 이어야 한다(§4-9) |
| `limits.max_open_drafts` | (선택, Chance 승인 흐름 `pr` 에서만 쓴다) 승인을 기다리는(또는 닫은 지 얼마 안 된) 초안 브랜치 수의 상한 — 값이 있으면 그 수에 닿았을 때 새 초안을 만들지 않는다(키가 없으면 이전과 같다). 1 이상 정수. 제한 재개 잠금이 켜져 있으면 필수이고 1 이상 3 이하(§4-9) |
| `limits.max_posts_per_week` | (선택) 굴러가는 7일(오늘을 포함해 오늘과 그 6일 전까지, KST 날짜 기준)에 만들어지는 글 수의 상한 — 모든 블로그·`defaults.limits` 에서 알려진 키이고 값이 있으면 1–14 정수(불리언 아님, 레지스트리 검증기가 거절). **읽는 곳은 제한 재개 잠금뿐이다**: 잠금이 켜져 있으면 Chance 의 값이 필수이고 1 이상 2 이하(L8)이며 생성기 가드가 이 값을 센다. 잠금이 꺼져 있거나 Chance 밖의 블로그는 읽지 않는다(키가 없으면 이전과 같다)(§4-9) |
| `resume_lock` | (**최상위**, 선택) `true` 면 제한 재개 잠금이 켜진다 — 사람 승인 없는 공개 경로를 코드로 막는다(§4-9, [`PUBLISH_PATHS.md`](./PUBLISH_PATHS.md)). 키가 없거나 `false` 면 이전과 같다. `true`·`false` 가 아닌 **값**은 켜진 것으로 읽고 오류다(L0 — 값 오타만). 키 **이름** 오타와 최상위 밖(`defaults`·블로그 항목과 그 안쪽 어느 깊이든)의 위치 오류는 오류다(K1·K2). **켜고 끄는 것은 T3** |
| `llm.models`, `llm.max_retries` | 모델 폴백 순서, 일시 오류 재시도 횟수 |
| `secrets` | `{역할: 환경변수(=Secrets) 이름}`. **값은 절대 쓰지 않는다.** 플랫폼별 필수 역할은 `registry.PLATFORMS`. `tistory`·`naver`는 `llm_api_key` **뿐**이다 — 다른 역할이나 이름에 `PASSWORD`·`PASSWD`·`PWD`·`COOKIE`·`SESSION`·`LOGIN`·`CREDENTIAL`이 든 시크릿은 레지스트리 검증(REG-1)이 막는다(구조적 보장은 시크릿 역할이 `llm_api_key` 뿐이라는 것이다 — 이름 검사는 실수를 막는 보조이고 포함 검사라 `PASS_WORD`·`TISTORY_PW` 같은 우회 철자는 통과한다. [`SECURITY_GUARDRAILS.md`](./SECURITY_GUARDRAILS.md) G-S7) |
| `ad_surface`, `protected_paths` | 광고(AdSense) 심사·수익 대상인지, 승인 없이 못 바꾸는 경로(`/`로 끝나면 폴더). `ad_surface: true`는 사이트 코드가 이 저장소에 있는 `jekyll-git` 블로그에만 쓴다 |
| `ads` | 광고 선언 `off`·`pending_gate`·`on`(적지 않으면 `defaults.ads` = `off`). 아래 '광고 선언' 절 |
| `health` | 워치독 기준: `max_gap_hours`, `max_failure_streak`. `max_unpublished_days`는 지금 **쓰이지 않는다**(UNPUBLISHED는 첫 발생부터 경고하도록 바뀌었다 — 호환을 위해 필드만 남김). 제한 재개 잠금이 켜진 Chance 는 `max_gap_hours` 에 7일을 더한 값으로 본다(§4-2 '주 단위 기준') |
| `source_policy` | (선택, `jekyll-git`만, 지금은 Chance) 외부 콘텐츠를 읽는 방식. `legacy`(기본 — 필드가 없어도 같다, 옛 동작이고 출력이 바이트까지 같다) · `allowlist`(허용 목록(Source Registry)의 ACTIVE Provider 만 읽는다: 피드·기사 페이지 발췌·구글 뉴스 해석기 호출 0, 외부 제목·요약·태그가 프롬프트·이력·로그에 들어가지 않고, ACTIVE 콘텐츠 Provider 가 0 이면 초록 결과 코드 `SOURCE_POLICY_NO_ACTIVE_PROVIDER`). 값이 틀리거나 읽지 못하면 느슨한 쪽(legacy)으로 떨어지지 않고 멈춘다. 설명 [`SOURCE_POLICY.md`](./SOURCE_POLICY.md). **`allowlist` 로 바꾸는 것은 T3**(정책) |
| `content_source` | (선택, `jekyll-git`만, 지금은 Chance) 글감의 출처. `feed`(기본 — 필드가 없어도 같다, 옛 동작이고 출력이 바이트까지 같다) · `facts`(구조화 Fact 경로: 허용 목록의 제공처가 준 구조화 자료를 규칙 기반 조립기가 글로 만든다 — AI 를 부르지 않는다). **`facts` 는 `source_policy: allowlist`·`languages: ["ko"]`·`publish_flow: pr` 위에서만** 받는다(검증이 어기면 거절). 값이 틀리면 조용히 `feed` 로 떨어지지 않고 멈춘다. 지금 `blogs.json` 의 Chance 항목에는 `facts` 가 적혀 있다. 설명 [`FACT_PATH.md`](./FACT_PATH.md) §15. **`facts` 로 바꾸는 것은 T3** |

`schedule.slots_kst` 는 **표시용**입니다(감사 BP-S1-9, 결함 D-419) — 코드가 읽지 않는 값이라 고쳐도 게시 시각이 바뀌지 않습니다. 게시 시각은 `generator.py` 의 `POST_HOURS_KST`(환경 변수, 기본 `9,18`)가 정하고 워크플로는 이 변수를 넘기지 않습니다. 시험 `tests/test_schedule_slots_display_only.py` 가 레지스트리의 값과 코드의 기본값이 같은지 대조합니다(어긋나면 빨강). 일정을 바꾸려면 코드(또는 워크플로 환경 변수)와 이 값을 함께 고칩니다.

시크릿 이름은 블로그마다 고유해야 하고(`shared_secrets` 예외), 값 전달은 [§6](#6-시크릿-전달-방식)을 따른다.

### 광고 선언(`ads`)과 신규 채널의 광고 원칙

**원칙(운영자 승인 2026-10-27, D6): 신규 채널(한글 Blogger·티스토리·네이버)은 품질 게이트를 통과하기 전까지 광고를 켜지 않는다 — 플랫폼 화면에서도.** 광고 정책의 반복·중대한 위반은 사이트가 아니라 계정 단위 조치(정지·폐쇄)로 이어질 수 있어, 한 채널의 문제가 같은 계정의 다른 사이트로 번지지 않게 채널을 광고 없이 시작하게 하는 구조적 장치다. 광고 정책은 사람의 검토나 큐레이션 없는 자동 생성 콘텐츠에 광고를 두지 말라고 안내한다(2026-10-27 채널 관리 계획 보고 §1·§7). 레지스트리의 `ads`는 광고를 실제로 켜고 끄는 스위치가 아니라 **의도 선언 + 실수 방지**다 — 광고는 각 플랫폼 화면(Blogger 레이아웃 등)에서 운영자가 켠다.

| 값 | 뜻 | 쓸 수 있는 곳 |
|----|----|---------------|
| `off` | 광고가 없다. 새 채널의 시작값(`defaults.ads`) | 모든 플랫폼 |
| `pending_gate` | 품질 게이트를 통과하면 켜려는 곳. 아직 광고 코드는 없다 | 모든 플랫폼 |
| `on` | 광고 코드가 사이트에 들어 있다(AdSense 승인 대기 중이어도 `on`) | `jekyll-git`만(광고 코드를 이 저장소가 관리한다) |

- **규칙(레지스트리 검증, REG-1)**: ① `ads`는 위 세 값 중 하나, 생략하면 `defaults.ads` ② `platform`이 `jekyll-git`이 아니면 `on` 금지 ③ `ad_surface: true`도 `jekyll-git`에만 ④ `defaults.ads`는 `off`로 고정(`ads`를 적지 않은 새 블로그가 광고를 켠 채 시작하지 않게 한다).
- **선언과 사실의 일치(검증기 REG-5)**: `jekyll-git` 블로그는 광고 표면(`protected_paths`)의 파일에 광고 코드(`adsbygoogle`·`googlesyndication`·`ca-pub-숫자`)가 있으면 `ads`가 `on`이어야 하고, `ads`가 `on`이면 광고 코드가 있어야 한다. 광고 코드를 넣거나 빼는 변경과 `ads` 값 변경은 한 묶음이라 둘 다 T3(사용자 승인)다 — 광고 표면 파일 쪽은 검증기 AD-1이 커밋 메시지의 `Ad-Surface-Approved: <사유>`를 요구하고, `ads` 값 쪽은 같은 표시를 붙이는 정책이다(기계가 확인하지 않는다). **REG-5 의 한계**: 광고 표면 파일을 검증기의 텍스트 읽기(`read_text`)로 읽으므로 확장자가 `TEXT_EXT`(`.md`·`.py`·`.yml`·`.yaml`·`.json`·`.html`·`.htm`·`.js`·`.css`·`.txt`·`.xml` 등) 밖이거나 2MB(`MAX_TEXT_BYTES`)를 넘는 파일은 읽지 못해 그 안의 광고 코드를 보지 못한다 — 광고 표면(`protected_paths`)에 그런 파일을 두지 않는다.
- **지금 값**: `chance` = `on`(홈 `index.html`에 광고 스크립트가 있다. 글 페이지에는 없다), `blogger_macat` = `off`, `blogger_kcyoon` = `off`(`ad_surface: false`). `pending_gate`·`on`으로 올리는 편집은 T3다.
- **품질 게이트 기준(제안, 2026-10-27 채널 관리 계획 보고 §6 — 운영자 승인 전)**: ① 사람이 읽고 승인한 글 10편 이상 ② 표본 5편의 사실 확인 오류 0 ③ 가드레일 탈락·오탐 기록 검토 ④ 해당 플랫폼의 광고 정책 확인. 통과 판단과 `pending_gate` → `on` 전환은 운영자가 한다.

## 4. 단계별 계약

| 단계 | 입력 → 출력 | 실패 시 |
|------|-------------|---------|
| **Plan** | 레지스트리 → 매트릭스(`python -m pipeline.plan --platform P [--only KEY] [--include-off]` — `--include-off`는 '인증 점검만 실행' 수동 실행 전용으로 정지한 블로그도 대상에 넣는다) | 레지스트리 검증 실패, `--only`에 레지스트리에 없는 key나 `--platform`과 다른 플랫폼의 key를 준 경우 → 워크플로 중단(종료 코드 1, 유효 key 안내). 대상(수동 실행이면 지정한 블로그, 아니면 그 플랫폼 전체)이 모두 `mode: off`이거나 없으면 대상 0개로 초록 + `::notice::`·요약을 남기고 `generate` 잡은 건너뜀 |
| **Auth check** | (Blogger 초안함 업로드·즉시 게시일 때만, 글을 만들기 **전에** 1회) 토큰 갱신 → `blogs.get` → 돌려준 블로그 주소가 레지스트리 `url`과 같은지. **쓰기 없음**(`pipeline/auth_check.py`) | 하나라도 실패하면 Gemini 호출·업로드·게시 없이 종료 1 또는 2(분류별 기준은 §4-1 '인증 점검 실패의 분류'), 이력에 `publish_failed`. 연습 실행은 Blogger에 접속하지 않는다 |
| **Source policy** | (Chance, `source_policy: allowlist` 일 때만) 레지스트리 값 → 허용 목록의 ACTIVE 콘텐츠 Provider 확인 → 0 이면 네트워크·모델 호출 없이 끝, 있으면 일반 흐름(피드·기사 페이지·해석기는 관문이 항상 거부, 프롬프트·이력·로그에는 자체 제목만). 외부 호출은 `pipeline/egress.py` 한 관문과 호출 목록 시험이 지킨다([`SOURCE_POLICY.md`](./SOURCE_POLICY.md)) | 허용 목록 파일을 읽을 수 없으면 종료 1(조용히 legacy 로 떨어지지 않는다). ACTIVE 0 은 실패가 아니라 `SOURCE_POLICY_NO_ACTIVE_PROVIDER`(초록, 종료 0) |
| **Fact 분기** | (Chance, `content_source: facts` 일 때만 — `generate_blog_posts` 안의 한 줄) 시작 안전장치 → 이력의 발행일로 오늘 낼 글감 정하기 → 제품별 어댑터(허용 목록 관문·호출 예산을 거친 읽기, 한 제품은 한 실행에 한 번) → 규칙 기반 조립기 → 머리말 검사·(켜져 있으면) 최소 품질 Gate → 글 한 편을 파일·이력(표식·`candidate_key`)에 쓰고 승인 흐름이면 초안 브랜치로. AI·피드·사진·프롬프트 없음([`FACT_PATH.md`](./FACT_PATH.md) §15) | 시작 조건 미충족·기다림·글감 없음은 정상 건너뜀(`FACT_NOT_READY`·`FACT_WAITING`·`FACT_NO_CANDIDATE`, 종료 0), 후보를 모두 건너뛰면 경고(`FACT_ALL_SKIPPED`, 종료 0) — 빨강이 되는 결과는 없다 |
| **Topic** | 프로필 시드·이력·타 블로그 제목 → 주제 1개 | 시드가 바닥나면 LLM으로 주제를 확장한다(확장 실패는 `llm_failed`, **종료 코드 1**). 그래도 없으면 `skipped_no_topic` 기록 후 정상 종료(경고 주석). 쿨다운·금지 주제·교차 중복 필터 통과 필수 |
| **Generate** | 프롬프트 + 프로필 추가 규칙 → 원문 | LLM 전부 실패 → `llm_failed` 기록, **종료 코드 1**(Actions 실패 알림) |
| **Gate** | 원문 → 파싱 → HTML 정화 → 정책·중복 검사 | 탈락 사유를 넣어 재작성(최대 `max_attempts`). 끝내 탈락이면 `rejected` 기록, 게시·저장 없음, 정상 종료 |
| **Publish** | 정화된 HTML + 면책 문구(Blogger 초안함·즉시 게시는 맨 위에 대표 사진 블록이 더해진다, §4-7) → 어댑터. `mode: auto`면 `draft=False`로 즉시 게시(`posted`), `mode: draft`+게시용 시크릿이면 `draft=True`(`isDraft`)로 Blogger 초안함에 업로드(`draft_uploaded`). 응답에 글 ID·주소(`url`)가 비어 있거나 요청과 다른 상태(초안인데 공개 등)면 실패로 본다 | 인증·API 오류 → `publish_failed` 기록, **종료 코드 1**. 어댑터가 분류하지 못한 예외(`PublishError` 밖)도 같다. 초안은 남긴다 |
| **Package** | (`mode: package`만) 정화된 HTML + 면책 문구 + 게이트 결과 → 소독(멘션·이슈 참조·펜스·HTML, G-L9) → GitHub 이슈 1개(`package_issued`, 공개 없음). 글을 만들기 **전에** 같은 채널에 열린 `초안` 이슈 수를 읽어 3건 이상이면 건너뛴다(적체 방지). 같은 초안(본문 첫 줄의 숨은 표지 `draft-id`)의 이슈가 이미 있으면 새로 만들지 않는다(멱등). 연습 실행은 본문만 만들어 실행 요약에 보이고 GitHub를 부르지 않는다 | 점검·생성 실패 → `publish_failed` + `PACKAGE_FAILED`(분류별 종료 코드: 권한·길이 초과 **2**, 그 밖 **1**, §4-1 분류표). 만든 글은 저장소 초안 파일로 남는다. 열린 초안 3건 이상은 실패가 아니라 `PACKAGE_BACKLOG`(종료 0) |
| **Record** | 이력 항목 추가(최근 200개 유지) + 초안 파일 저장(최근 120개) | 이력 파일이 손상돼 있으면 **덮어쓰지 않고** 종료 코드 1 (fail closed) |
| **Deploy** | (`jekyll-git`) 커밋 push 후 `pages.yml` dispatch(승인 흐름 `pr`은 dispatch 를 하지 않는다: PR 병합이 push 이벤트를 만들어 배포를 실행시킨다 — §4-4). 배포 뒤 `verify` 잡이 새 글의 공개 주소가 열리는지 확인(§4-3) | dispatch 실패 시 워크플로 실패. 새 글이 마감(12분)까지 공개 주소에서 안 열리면 배포 실행이 빨강이 되어 워치독이 알린다 |
| **Observe** | 워치독: 이력·마지막 커밋·최근 실행 → `[Watchdog]` 이슈 | 이슈 생성/자동 해소 |

종료 코드: `0` 정상(건너뜀 포함) / `1` 인프라 실패 / `2` 설정 오류.

## 4-1. 건너뜀·종료 규약 (스킵 코드)

"할 일이 없어서", 또는 "조건이 안 맞아서" 끝나는 실행도 **왜** 끝났는지 남긴다. 초록 체크는 "프로그램이 오류 없이 끝났다"는 뜻일 뿐 "글이 올라갔다"는 뜻이 아니기 때문이다(2026-10-25 진단: Chance는 슬롯 시각이 된 스케줄 실행 13회 중 11회가 글 없이 초록으로 끝났고, Blogger는 게시 시크릿이 없어 초안만 만든 채 초록이었다).

한 줄 규격: `[SKIP] code=<코드> key=값 ...` — Actions 로그에서 `[SKIP]`로 찾고, 같은 코드가 실행 요약(Step Summary)에도 쓰인다. Blogger 러너(`pipeline/run.py`)의 실행 요약은 어느 경로든(초안 패키지 경로 포함: `### [티스토리] 블로그 이름`) 첫 줄이 `### [채널 라벨] 블로그 이름`(레지스트리의 `channel.label`·`name`, 예: `### [Blogger 영문] Blogger (macat0722)`·`### [Blogger 한글] Blogger (kcyoon)`, `summary_head()`)이고 그 아래 줄(`- 결과: **코드** — …`·URL·안내·Gemini 호출)은 이 규약의 코드와 같다(2026-10-27 이전에는 첫 줄이 블로그 key였다).

| 수준 | 의미 | 처리 | 종료 | 코드 |
|------|------|------|------|------|
| 정상 건너뜀 | 지금 할 일이 아님 | 초록 + 로그 한 줄(Blogger의 `PAUSED`·`MODE_OFF`·`DAILY_CAP`·`UPLOAD_SKIPPED`는 `::notice::` 주석도) | 0 | `OUT_OF_WINDOW`(첫 게시 시각 전), `ALREADY_PUBLISHED`(그 슬롯 글이 이미 있음), `DRAFT_PENDING`(승인 흐름: 그 슬롯의 초안이 승인(PR 병합)을 기다리는 중이거나 닫혀 폐기됨 — 같은 슬롯을 다시 만들지 않음, §4-4), `PAUSED`(`PIPELINE_PAUSE`), `MODE_OFF`(레지스트리 mode off), `DAILY_CAP`(Blogger 하루 상한 소진), `DRY_RUN`(연습 실행), Blogger: `UPLOAD_SKIPPED`(Blogger 초안함에 올릴 차례인데 게시용 시크릿이 하나도 없어 **저장소 파일에만 저장** — 글은 만들어지고 이력은 `draft`, 요약에 등록할 시크릿 **이름**이 남는다), 초안 패키지: `PACKAGE_BACKLOG`(같은 채널에 열린 `초안` 이슈가 3건 이상이라 **새 초안을 만들지 않음** — Gemini·이슈·이력 없음, `::notice::`와 요약. 이슈를 발행해 닫으면 다음 실행부터 풀린다) |
| 정상 건너뜀(소스 정책) | `chance.source_policy: allowlist` 인데 허용 목록에 ACTIVE 콘텐츠 Provider 가 없어 읽을 곳이 없음(외부 호출 0 — 빨강인 `ALL_LANES_EMPTY` 와 다르다, [`SOURCE_POLICY.md`](./SOURCE_POLICY.md)) | 초록 + `::notice::` + 로그 한 줄(`[SKIP]`) + 요약 | 0 | `SOURCE_POLICY_NO_ACTIVE_PROVIDER` |
| 정상 건너뜀(Fact 경로) | `chance.content_source: facts` 를 켠 뒤: 시작 조건(허용 목록 모드·승인 흐름·국문 단독·레지스트리 검증·제공처 ACTIVE·자체 이미지)이나 이력 파일 읽기를 못 채웠거나(`FACT_NOT_READY`) 차례인 글감이 일별 제품의 시각 하한 때문에 기다리거나(`FACT_WAITING`) 오늘 낼 글감이 없음(`FACT_NO_CANDIDATE`)([`FACT_PATH.md`](./FACT_PATH.md) §15) | 초록 + `::notice::` + 로그 한 줄(`[SKIP]`) + 요약 | 0 | `FACT_NOT_READY`·`FACT_WAITING`·`FACT_NO_CANDIDATE` |
| 경고(Fact 경로) | Fact 후보는 있었지만 모두 건너뜀(자료 부족·호출 거부·검사 탈락) — 다음 실행이 다시 시도 | 초록 + `::warning::` + 요약(건너뛴 글감과 사유) | 0 | `FACT_ALL_SKIPPED` |
| 경고 | 게시하려 했는데 못 했지만 다음 실행에서 다시 시도 | 초록 + `::warning::`(노란 주석) + 요약 | 0 | `ALL_REJECTED`(후보는 있었으나 Gemini 건너뜀·응답 형식 오류·제목 유사·본문 검증 탈락으로 전부 탈락 — 첫 분야의 후보가 모두 탈락하면 같은 실행에서 다음 분야로 이어서 시도하고(분야 합산 `MAX_ATTEMPTS`건) 그래도 글이 없을 때다. 후보별 사유는 `::warning::` 한 줄과 실행 요약에 남는다. 수동 실행은 예외로 빨강), `ALL_DUPLICATES`(검증된 기사는 있었지만 모두 이미 쓴 글과 비슷 — 뉴스가 뜸한 때), `NO_CANDIDATES`(시간 상한으로 일부 분야만 시도하고 후보 없음), `NO_MATCH`(수동 주제 요청과 연결되는 검증된 기사 없음), `DRAFT_CHECK_FAILED`(승인 흐름: 슬롯 시각인데 초안 브랜치를 확인하지 못해(`git ls-remote` 실패) 이번 실행만 건너뜀 — 다음 실행이 다시 확인, §4-4), Blogger: `NO_TOPIC`(시드·확장 후에도 쓸 주제 없음), `GATE_REJECTED`(재작성 끝에도 게이트 탈락) |
| 실패 | 발행하려던 실행이 0건으로 끝난 이상 신호 | **빨강** + `::error::` + 요약 | 1 | `ALL_LANES_EMPTY`(모든 분야에 검증을 통과한 기사가 한 건도 없음), `SOURCES_UNREACHABLE`(시도한 뉴스 소스가 모두 수집 실패 — 네트워크·소스 장애), `DRAFT_BRANCH_ONLY`(승인 흐름: 초안 브랜치와 이력은 올라갔는데 승인 PR 을 열지 못함 — 저장소 설정 'Allow GitHub Actions to create and approve pull requests'가 꺼져 있는 경우 등. 글은 잃지 않았고 다음 실행의 정리가 PR 을 다시 연다. `초안 올리기` 단계의 실행 요약과 고정 문장 `::error::`에 남는다, §4-4), Blogger: `LLM_FAILED`·`EXPAND_FAILED`(주제 확장 실패)·`PUBLISH_FAILED`(게시·초안함 업로드 실패. 어댑터가 분류하지 못한 예외도 포함, `reason=`으로 분류하고 `target=draft`/`publish`로 구분)·`HISTORY_WRITE_FAILED`(업로드·게시는 끝났는데 이력 파일을 쓰지 못함 — 글 ID·주소는 로그와 요약에 남고, 같은 날 다시 실행하기 전에 Blogger를 확인)·`AUTH_CHECK_FAILED`(인증 점검 실패 중 종료 1인 분류: `auth_expired`·`network`·`bad_response`·`api_error`·`unexpected` — 아래 분류표), 초안 패키지: `PACKAGE_FAILED`(GitHub 이슈를 읽거나 만들지 못함 중 종료 1인 분류: `network`·`bad_response`·`api_error`·`unexpected`, `stage=precheck`(글을 만들기 전 점검)·`issue`(이슈 만들기) — 아래 분류표) |
| 설정 오류 | 사람이 고쳐야 하는 설정 | **빨강** + `::error::` + 요약 | **2** | Blogger `SECRETS_MISSING`(즉시 게시인데 게시용 시크릿이 없거나, 초안함 업로드인데 **일부만** 있음 — 글을 만들기 전에 멈춘다, 초안·이력 없음, 시크릿 **이름**만 표시)·`INVALID_PUBLISH`(`BLOGGER_PUBLISH` 값을 알 수 없음)·`TOPIC_BLOCKED`(수동 `topic`이 프로필의 금지 주제 낱말에 걸림 — Gemini·Blogger를 부르기 전에 멈추고 이력·초안은 남지 않는다. 걸린 낱말은 로그·요약에 남고 `::error::` 주석은 입력 문자열이 없는 고정 문장이다)·`AUTH_CHECK_FAILED`(인증 점검 실패 중 종료 2인 분류: `auth_failed`·`blog_mismatch`)·레지스트리 검증 실패, 초안 패키지: `SECRETS_MISSING`(`GITHUB_TOKEN`·`GITHUB_REPOSITORY` 없음 — Gemini를 부르기 전에 멈춘다)·`INVALID_PUBLISH`(이 채널에서 `BLOGGER_PUBLISH`·`--publish`를 씀)·`AUTH_CHECK_UNSUPPORTED`(`--auth-check` — 점검할 계정 인증이 없다. 조용히 이슈를 만들지 않으려고 거절한다)·`PACKAGE_FAILED`(분류 `auth_failed`·`too_long`, `stage=build`는 연습 실행에서 본문이 한도를 넘음) |

승인 흐름(`publish_flow: pr`)에서 글을 만든 실행의 결과는 `PUBLISHED` 대신 `DRAFT_CREATED`(초록, 요약 '초안을 만들었습니다')이고, 올리기 단계의 요약은 `DRAFT_OPENED`(PR 을 열었음, 종료 0) 또는 `NO_DRAFT`(이번 실행에서 만든 초안이 없음, 종료 0)이다. 위 표의 `DRAFT_*` 코드와 함께 §4-4에 정리했다.

**Blogger 실행(`pipeline/run.py`)의 처리 순서**: `PIPELINE_PAUSE` → `mode: off` → `BLOGGER_PUBLISH` 값 검사(알 수 없으면 종료 2) → 게시용 시크릿 점검(즉시 게시인데 없거나 초안함 업로드인데 일부만 있으면 종료 2) → **수동 `topic` 금지 주제 검사**(프로필의 `banned_topic_patterns`에 걸리면 `TOPIC_BLOCKED`, 종료 2 — 이력 읽기보다 앞이라 상태 파일 문제에 가리지 않는다) → 초안함 업로드인데 게시용 시크릿이 하나도 없으면 `UPLOAD_SKIPPED`로 저장소 파일에만 저장(주제 검사 뒤에 둔다 — 막힌 주제로 아무것도 저장하지 않고 멈추는 실행에 '저장합니다' 안내가 먼저 나오면 모순이다. D-64 ⑦ N-7) → 이력 읽기(손상이면 종료 1) → 하루 상한(`--topic` 지정은 이것을 우회하지만 금지 주제 검사는 우회하지 못한다) → LLM 키(없으면 종료 2) → **인증 점검**(업로드·게시일 때만, 실패하면 종료 1 또는 2) → 주제 → 생성·게이트 → 연습 실행/즉시 게시/초안함 업로드/저장소 초안. 인증 점검을 글 생성 앞에 둔 이유: 인증이 깨진 날 무료 Gemini 호출을 쓰지 않고, 같은 계정의 다른 블로그 ID 를 넣은 사고를 글을 만들기 전에 막는다.

**초안 패키지 실행(`mode: package`, 티스토리·네이버)의 처리 순서**: `PIPELINE_PAUSE` → `mode: off` → `--auth-check` 거절(`AUTH_CHECK_UNSUPPORTED`) → `BLOGGER_PUBLISH` 값 검사(알 수 없거나 `auto`가 아니면 종료 2 — 이 채널에는 즉시 게시·초안함·파일만 저장이 없다) → **수동 `topic` 금지 주제 검사** → 이력 읽기(손상이면 종료 1) → 하루 상한(`package_issued`도 센다, `--topic` 지정은 우회) → LLM 키(없으면 종료 2) → **초안 패키지 사전 점검**(연습 실행이 아닐 때만: `GITHUB_TOKEN`·`GITHUB_REPOSITORY`가 없으면 종료 2, 같은 채널에 열린 `초안` 이슈를 읽어 3건 이상이면 `PACKAGE_BACKLOG`로 종료 0 — `--topic`도 이것은 우회하지 못한다, 읽기에 실패하면 `PACKAGE_FAILED stage=precheck`) → 주제 → 생성·게이트 → 이슈 만들기(연습 실행은 본문만 만들어 실행 요약에 보이고 GitHub를 부르지 않는다. 호출 0회). Blogger의 시크릿 점검·인증 점검은 하지 않는다(필요한 것은 Gemini 키와 워크플로가 넘기는 `GITHUB_TOKEN`뿐). 사전 점검을 글 생성 앞에 둔 이유는 Blogger의 인증 점검과 같다: 권한이 깨진 날 무료 Gemini 호출을 쓰지 않는다.

| 초안 패키지 실패 분류(`reason=`) | 뜻 | 종료 | 사람이 할 일 |
|----------------------------------|----|------|--------------|
| `auth_failed` | 401·403·404·410 — 이슈를 읽거나 쓸 권한이 없다·저장소를 못 찾는다·저장소의 Issues 기능이 꺼져 있다 | 2 | 워크플로 `permissions`에 `issues: write`가 있는지, Settings > Actions > General의 Workflow permissions, 저장소 Issues 기능을 확인 |
| `too_long` | 초안이 이슈 본문 한도(65,536자, 안전 한도 60,000자)에 안 들어간다 — **잘라서 올리지 않는다**(끊긴 글이 발행되지 않게). GitHub를 부르기 전의 입력 문제(`stage=build`, 연습 실행과 같다) | 2 | 프로필 `length.max_chars`를 줄인다 |
| `invalid_draft` | AI가 만든 제목이나 본문이 정화한 뒤 비었다(스크립트·태그뿐인 출력 — 게이트는 이런 제목을 거르지 않는다)거나 입력 모양이 어긋난다. GitHub를 부르기 전의 입력 문제(`stage=build`)라 이슈는 만들어지지 않았다 | 2 | 로그를 확인한다. 다음 실행이 새 글을 만든다. 되풀이되면 프로필의 제목·본문 규칙을 점검 |
| `network` | 연결 실패·시간 초과(읽기는 2번 더 시도한 뒤에도). **이슈 만들기(`stage=issue`)에서는 만들어졌는지 모른다** | 1 | 이슈 목록(라벨 `초안`)을 먼저 확인한 뒤 필요하면 다시 실행. 같은 요청을 자동으로 다시 보내지 않는다 |
| `bad_response` | 응답에 이슈 번호·주소가 없다, JSON이 아니다. **이슈 만들기에서는 만들어졌을 수 있다** | 1 | 이슈 목록에서 초안이 만들어졌는지 확인한 뒤 다시 실행 |
| `api_error` | 429·5xx(읽기는 재시도 뒤에도), 호출 한도, 그 밖의 HTTP 오류. 이슈 만들기에서 **4xx(429 포함)는 거절된 것이라 만들어지지 않았고**, 5xx는 만들어졌는지 모른다 | 1 | 로그를 확인하고 다시 실행(5xx면 먼저 이슈 목록 확인) |
| `unexpected` | 어댑터 밖의 예외 | 1 | 로그를 확인 |

**이슈 만들기 요청은 한 번만 보낸다(자동 재시도하지 않는다) — 만들어졌는지 모호하면 멈춘다**: 서버가 이미 이슈를 만들었는데 응답만 잃은 경우(시간 초과·연결 끊김·502 등) 같은 요청을 다시 보내면 같은 글의 이슈가 둘이 되기 때문이다. 그래서 모호한 실패(응답을 못 받음·5xx·이상한 응답)는 3초 기다렸다가 같은 초안 번호(숨은 표지)를 **한 번만** 찾는다 — 있으면 그 이슈를 결과로 쓰고(성공, `[참고]` 줄), 없거나 찾는 읽기도 실패하면 다시 만들지 않고 `PACKAGE_FAILED`(종료 1)로 멈추며 안내에 '초안 이슈가 만들어졌을 수 있으니 재실행 전에 라벨 `초안` 이슈 목록을 확인하세요'가 붙는다. HTTP 4xx로 거절된 실패(권한·검증·호출 한도)는 만들어지지 않았음이 확실해 그 안내 없이 바로 실패로 끝나고 다음 실행이 다시 한다. 이슈를 만들다 실패하면 이력은 `publish_failed`(이슈 번호 없음 — 하루 상한에 세지 않는다)이고 만든 글은 저장소 초안 파일에 남는다. 표지의 해시는 제목·본문에서 만들어지므로 이 멱등은 **같은 글을 다시 올리려는 시도**만 막는다 — 같은 날 다른 글이 만들어지면(이력이 사라진 뒤의 재실행 등) 이슈가 또 생긴다.

글을 어디까지 보내는지(전달 방식)는 `BLOGGER_PUBLISH`(수동 실행 입력 `publish`)와 레지스트리 `mode`로 정해진다. 정기 실행은 입력이 비어 `mode`를 따른다:

| `BLOGGER_PUBLISH` | `mode: draft` | `mode: auto` |
|-------------------|---------------|--------------|
| 비어 있음 · `auto` (정기 실행) | Blogger 초안함에 업로드 | 즉시 게시 |
| `draft` (수동 입력 기본값) | Blogger 초안함에 업로드 | Blogger 초안함에 업로드 |
| `publish` (`on`·`1`·`true`·`yes`) | 즉시 게시 | 즉시 게시 |
| `off` (`0`·`false`·`no`) | 저장소 파일에만 저장 | 저장소 파일에만 저장 |
| 그 밖의 값 | 설정 오류(종료 2) | 설정 오류(종료 2) |

초안함에 올리는 글은 공개되지 않는다. 운영자가 Blogger 화면에서 확인한 뒤 직접 게시한다. 저장소의 `_blogger_drafts/` 사본은 어느 전달 방식에서도 그대로 남는다. 연습 실행(`dry_run`)은 어느 쪽이든 Blogger에 접속하지 않는다.

게시 대상 실행이 이유·기록 없이 초록으로 끝나는 경로는 없다(조건 12,960가지 열거로 확인한 독립 검증, 2026-10-25. 초안함 업로드 모드를 넣은 뒤에는 `tests/test_draft_upload.py`가 모드×입력×시크릿×하루 상한 격자와 인증 점검→글 생성→게시 단계 경로를 기준 모델과 비교하며 같은 불변식을 확인한다). 하루 상한은 게시되지 않은 초안과 초안함에 올린 초안도 센다(`posted`·`draft`·`draft_uploaded`·`generated_unpublished`. 실패·탈락한 실행은 세지 않는다. `BLOGGER_PUBLISH=off` 수동 실행은 같은 날 정기 게시를 `DAILY_CAP`으로 건너뛰게 한다 — 상한의 의미 유지는 T3). 같은 글이 두 번 올라가는 것은 이력(하루 상한과 제목 중복 게이트 DUP_SAME)으로 막는다. 그래서 업로드·게시가 끝나면 **이력을 먼저 쓰고** 저장소 초안 파일(감사용 사본)을 나중에 쓴다: 사본 저장이 실패해도 이력은 남고(`::warning::`, 올라간 글이 없는 저장소 파일 전용 실행이면 빨강), 이력 쓰기가 실패하면 예외로 죽지 않고 글 ID·주소를 로그와 요약에 남긴 채 빨강(종료 1, `HISTORY_WRITE_FAILED`)으로 끝나며 같은 날 다시 실행하기 전에 Blogger를 확인하라고 알린다(이 경우에는 이력이 없어 상한이 막아 주지 못한다). 운영자가 Blogger에서 초안을 지웠는지는 알 수 없다. `mode: draft`여도 수동 실행에서 `publish` 입력을 `publish`로 고르면 즉시 게시한다(기존 동작이며, 막을지는 T3 결정). 로그·요약에 쓰는 외부·AI 유래 문자열(제목·사유·예외 문구)은 `pipeline/console.py`의 `one_line()`(한 줄로 접고 `::`·`##[`를 위치와 상관없이 무력화)·`md_cell()`(요약 표용 마크다운 이스케이프)을 거치고, `::warning::`·`::error::` 주석에는 고정 문장만 쓴다. 오류 문구에서는 비밀 모양 패턴과 이 실행이 가진 실제 시크릿 값(블로그 ID·클라이언트 ID·시크릿·refresh token)을 글자 그대로 가린다(`pipeline/publishers/base.py` `redact()`).

**인증 점검 실패의 분류와 종료 코드**(`pipeline/auth_check.py`, [`ENGINEERING_GUIDE.md`](./ENGINEERING_GUIDE.md) R6의 '설정 오류 2 / 인프라 실패 1'): 2는 사람이 설정(블로그 ID·계정 권한·클라이언트 값)을 고쳐야 하고 다시 실행해도 같은 결과인 실패, 1은 시간이 지나 생기는 외부 상태(토큰 만료·폐기)나 일시 오류(네트워크·API 오류)다. 로그에는 `[SKIP] code=AUTH_CHECK_FAILED reason=<분류> exit=<종료 코드>`와 고정 문장의 `::error::`가, 이력에는 `publish_failed`(분류가 `reasons[0]`)가 남고 Gemini·업로드·게시는 하지 않는다. 블로그 주소가 다를 때 응답의 주소·이름은 같은 계정의 다른 블로그 정보가 공개 로그에 남지 않도록 출력하지 않는다. **고정 문장·원인 줄·실행 요약 속 시크릿 이름은 그 블로그 항목(`blog["secrets"]`)의 이름이다** — 영문은 `BLOGGER_*`, 한글은 `BLOGGER_KO_*`(`auth_check.sentence_for(code, secrets)`가 문장의 자리표시자를 채우고, 어댑터는 `secret_names`로 블로그 ID 형식 안내를 채운다. 이름을 받지 못하면 영문 이름). 한글 실행의 실패를 보고 영문 시크릿을 고치러 가는 일이 없게 한 것이다(독립 검증 N3). 아래 표의 시크릿 이름은 영문 Blogger 기준이고 한글은 `BLOGGER_KO_*` 로 읽는다.

| 분류(`reason=`) | 뜻 | 종료 | 사람이 할 일 |
|-----------------|----|------|--------------|
| `auth_expired` | 토큰 갱신이 `invalid_grant`·만료·폐기로 거부됨 | 1 | OAuth 동의 화면이 'In production'인지 확인하고 토큰을 새로 받아 `BLOGGER_REFRESH_TOKEN` 시크릿을 갱신 |
| `auth_failed` | 토큰 갱신의 그 밖의 거부(클라이언트 ID·시크릿 불일치 등) 또는 `blogs.get`의 400(블로그 ID 형식 오류로 보임)·401·403·404(권한 없음·블로그 없음) | 2 | `BLOGGER_BLOG_ID`·`BLOGGER_CLIENT_ID`·`BLOGGER_CLIENT_SECRET` 시크릿, Blogger API 사용 설정, 로그인한 계정의 블로그 권한을 확인 |
| `blog_mismatch` | 인증은 통과했지만 돌려준 블로그 주소가 레지스트리 `url`과 다름(스킴·`www.`·끝 슬래시·국가별 blogspot 도메인 차이는 무시) | 2 | `BLOGGER_BLOG_ID`가 이 블로그의 ID인지 확인(커스텀 도메인이면 레지스트리 `url`을 고친다) |
| `network` | 연결 실패·시간 초과(재시도 2회 뒤에도) | 1 | 잠시 뒤 다시 실행 |
| `bad_response` | 응답에 필요한 값이 없음(`blogs.get`에 `url` 없음 등) | 1 | 로그를 확인하고 다시 실행 |
| `api_error` | 그 밖의 HTTP 오류(429·5xx는 재시도 2회 뒤에도), 403이지만 사유가 호출 한도(쿼터·속도 제한: `rateLimitExceeded` 등)인 것, 알 수 없는 분류 | 1 | 로그를 확인하고 다시 실행 |
| `unexpected` | 어댑터 밖의 예외(라이브러리 미설치 등) | 1 | 로그를 확인 |

게시 단계의 실패(`PUBLISH_FAILED`)는 같은 분류 이름을 쓰지만 종료 코드는 항상 1이다(글을 올리다 실패한 것은 인프라 실패로 본다).

**단독 인증 점검**(`python -m pipeline.run --blog KEY --auth-check`, 워크플로 수동 입력 `인증 점검만 실행`, 환경변수 `BLOGGER_AUTH_CHECK=1`): 글을 만들지 않고 위의 인증 점검만 한다.

- 쓰기 0(이력·초안·저장소 커밋이 없다), Gemini 호출 0회(Gemini 키도 필요 없다). `BLOGGER_PUBLISH`·`--topic`·하루 상한은 읽지 않는다
- 정지(`mode: off`) 중에도, 연습 실행(`dry_run`)이 켜져 있어도 실제로 점검한다(쓰기가 없고, 시크릿을 등록한 직후 mode 를 켜기 **전에** 확인해야 하기 때문이다). `PIPELINE_PAUSE`는 따른다(`PAUSED`, 종료 0). 워크플로에서는 `plan`이 `--include-off`로 정지한 블로그도 대상에 넣는다
- 종료 코드는 위 분류표와 같다: 0 통과(`::notice::`와 요약 `AUTH_CHECK_OK` — 확인한 시크릿 **이름**만 보이고 값은 없다) · 1 인프라(`auth_expired`·`network`·`bad_response`·`api_error`·`unexpected`) · 2 설정(`SECRETS_MISSING` — 게시용 시크릿이 하나도 없으면 요약에 '시크릿 없음', 일부만 없으면 '시크릿 일부 없음'; `auth_failed`; `blog_mismatch`)
- 시크릿을 등록한 직후와 토큰을 새로 받은 직후에 1회 실행한다. **주 1회 정기 점검은 새 예약(cron) 작업이라 T3**이므로 이번 변경에 넣지 않았다. 후속 작업에서 기존 워치독 실행에 붙이는 방안을 먼저 검토한다(새 예약을 만들지 않는 쪽)

위 코드는 **실행 전체의 결과**다. 분야 하나가 비었을 때는 폴백으로 다음 분야로 넘어가기 전에 `[SKIP] code=LANE_EMPTY lane=… sources=… failed=… fetched=… passed=… reasons=…` 한 줄을 남겨 왜 비었는지(소스 수, 수집 실패 수, 받은 기사 수, 통과 수, 탈락 사유 개수)를 알 수 있게 한다. 폴백으로 정상 발행한 실행에도 이 줄이 찍히므로 로그 검색은 `code=LANE_EMPTY`(분야 단위)와 실행 결과 코드를 구분해서 한다.

**Chance 기사 탈락 사유 코드**(`generator.py` `DROP_LABELS`, 소스별 `소스 X: N건 중 M건 사용 (탈락: …)` 줄과 요약 표에 같은 코드):

| 코드 | 뜻 |
|------|----|
| `NO_TITLE` | 제목 없음 |
| `NOT_TECH` | 기술 키워드가 아님(`tech_filter` 소스만) |
| `EXCLUDED` | 소스별 제외 규칙(`exclude_title`)에 걸림 — 약관이 빼라고 한 것, 글감이 못 되는 공지·퀴즈 등 |
| `OFF_TOPIC` | 제목·분류 태그에 이 분야 주제어(`topic_regex`)가 없음 |
| `AGE` | 72시간 초과(2026-10-26에 36시간에서 늘림 — 주말 공급 공백, D-62) |
| `UNTRUSTED` | 게시자가 그 분야의 신뢰 목록(`TRUSTED_SOURCE_DOMAINS`)에 없음 |
| `UNCHECKED` | 소스당 5건 검사 한도를 넘어 검사하지 않음 |
| `UNRESOLVED` | 기사 원문 주소를 얻지 못했거나 주소 모양이 안전하지 않음(공백·꺾쇠·따옴표·역슬래시·괄호·대괄호가 들었거나 http(s)가 아님). 구글 뉴스 링크 해석(`google` 키 소스)은 지금 쓰는 소스가 없다 |
| `HOST_MISMATCH` | 게시자와 원문 주소의 사이트가 다르거나 원문이 신뢰 목록 밖 |
| `SHORT_SUMMARY` | 요약이 100자 미만(원문 발췌도 실패) |
| `DUPLICATE` | 기존 글과 제목이 비슷(후보 단계) |

요약 표의 '검증 통과'는 소스당 10건 상한·소스 간 같은 제목 병합·`DUPLICATE` 제거를 하기 **전**의 수이고, '후보'는 그 뒤 최대 3건(`MAX_ATTEMPTS`)이다. 소스마다 '받은 기사 = 검증 통과 + 탈락 사유 합'이 성립하며, '검증 통과'가 있는데 '후보'가 0이면 전부 기존 글과 비슷했다는 뜻이다(`ALL_DUPLICATES`). 요약에는 그 실행에서 나온 코드의 뜻을 한 줄로 붙인다.

**Chance 소스와 약관 점검**(`generator.py`의 `NEWS_SOURCES`·`TRUSTED_SOURCE_DOMAINS`·`TERMS_BLOCKED_DOMAINS`, 2026-10-26 출처 개편): 소스는 분야마다 **약관을 읽고 이 용도(출처를 밝히고 요약해 새 글을 쓰는 것)가 허용된다고 판단한 직접 RSS**만 둔다. 2026-10-26에 미국 외 해외 소스(EU 집행위원회 계열·캐나다 통계청·영국 정부 GOV.UK)를 더하고 전자신문을 뺐다(조사 근거: [`docs/analysis/2026-10-26_overseas-sources.md`](./analysis/2026-10-26_overseas-sources.md)). 구글 뉴스 검색 소스 14개는 링크가 게시자 원문 주소로 풀리지 않아 통과율이 0.4%였기에 뺐다(약관 해석은 법률 판단이 아니다).

| 분야 | 소스(약관 점검 allowed) | 소스별 규칙 |
|------|------------------------|-------------|
| 과학·환경 | NASA | APOD·취재진 초대·행사 안내(`exclude_title`)와 사진 설명·Glenn 센터 음향 연구실 소개 쪽(`exclude_link`) 제외(센터 소식 기사는 살린다). NASA의 AI 이용 안내(정보를 NASA에 직접 귀속하지 말 것)에 따라 작성 지침 한 줄(`prompt_rule`)과 글 끝 고지문(`notice`, 정확성 면책 포함) |
| 과학·환경 | European Commission · Environment, European Commission · JRC | CC BY 4.0(집행위원회 법적 고지: 출처 표시·변경 표시가 조건). **Eurostat 소식(자체 고지가 따로 있음)·Horizon 매거진(기자 이름·바닥글 의무)·Press Corner 보도자료(재사용 조건을 확인하지 못함)는 주소로 뺀다**(`exclude_link`: `/eurostat/`·`/horizon-magazine/`·`/commission/presscorner/`), 연설·성명·선언 제목 제외, 모집·신청 안내는 Environment 만 제외. JRC는 국방·안보 분류 글 제외(`exclude_tags`). 글 끝에 인용 줄(`citation`: 제목·기관·날짜·원문 주소·© European Union·라이선스 링크)과 고지문(AI 작성·바뀐 부분 있음·집행위원회가 검토·보증하지 않음) |
| 과학·환경 | GOV.UK · Environment & Energy | 영국 정부(DESNZ·Defra) 뉴스 Atom. **OGL v3.0**: 출처 표시("Contains public sector information licensed under the Open Government Licence v3.0.")와 보증 암시 금지가 조건. 보도 기사(`/government/news/`)만 쓰고 연설·정책 문서·사례 소개는 `exclude_link`로, 인사·신청 안내·성명·선거·전쟁 소재·민감 주제는 `exclude_title`로 뺀다. 기사 페이지를 읽지 않는다(`no_page_fetch` — 메타 설명이 피드 요약과 같음). 글 끝에 인용 줄(제목·GOV.UK·날짜·원문 주소·OGL 문구와 링크)과 고지문(AI 작성·바뀐 부분·정부가 검토·보증하지 않음·공식 입장이 아님), 작성 지침(정부의 계획·주장과 확인된 사실 구분, 정당·선거·장관 평가 금지, 의학 조언 금지) |
| 사회·정책 | UN News — **보류(`pending`)** | 유엔에 알리는 일과 robots.txt 확인(D-63)이 끝날 때까지 읽지 않는다(로그에 `소스 UN News: 보류 — …` 한 줄). 풀면 'World News in Brief' 제외, 글 끝 고지문 |
| 사회·정책 | European Commission(소식), Statistics Canada · society | 집행위원회 소식: 국채 입찰 공지·모집 안내·위원 방문 예고·연설·성명·선거·정치광고·`democracy` 분류 글 제외(Pew와 같은 중립 원칙). 통계청: 교육·인구·범죄·원주민·이민·장애·주거 등 주제어(`topic_regex`)만, 기술 공지·부문 물가지수·자살·약물 과다복용·성폭력·살인·가정·친밀한 관계·성별 기반 폭력·아동 학대 제외. 통계청 약관 문구 `Adapted from Statistics Canada, …`(`citation`)와 고지문, 수치를 그대로 쓰라는 작성 지침(`prompt_rule`) |
| 사회·정책 | European Commission · Employment & Social Affairs (R-119 A, 2026-11-05) | 집행위 고용·사회(EMPL) 소식 — 같은 집행위 약관·고지문·지침(`_EC_*`). 연설·성명·방문 예고·모집·웨비나·팟캐스트 제목, 위원 성명(분류 태그 `Statement`)·행사 안내(태그 `Events`), Press Corner·Eurostat·Horizon 매거진 주소를 뺀다. **Cedefop 이 쓴 글(태그 `Cedefop`)도 뺀다** — 이 피드에는 Cedefop 글이 섞여 들고(2026-11-05 표본 30건 중 7건) Cedefop 법적 고지는 요약·번역 같은 가공 허용을 적지 않아 R-119 에서 보류한 곳이다. 기사 페이지를 읽지 않는다(`no_page_fetch`) |
| 문화·미디어 | Pew Research Center | 제목·분류 태그에 미디어·온라인 주제어가 있는 것만(`topic_regex`), 선거·정당·퀴즈·보고서 부속 쪽(`exclude_title`)과 뉴스레터 모음(`exclude_link`)·방법론·선거 분류 글(`exclude_tags`) 제외, 기사 페이지를 읽지 않음(`no_page_fetch`, Pew 약관의 스크래핑 금지), 약관 §2 인용 줄(`citation`)과 번역 면책 문장이 든 고지문 |
| 경제·일 | Federal Reserve(보도자료) | 제재·인가 승인·이의 없음 통보 건 제외, 글 끝 고지문. 그 건들을 빼면 주 1~2건이라 연준만으로는 대부분 비어 있어 아래 소스를 더했다(D-62) |
| 경제·일 | European Commission · Energy, Statistics Canada · economy | Energy: 평일 거의 매일 나오는 에너지·경제 소식(연설문·성명·위원 방문 예고·모집·의견 수렴 공지·Eurostat 소식·보도자료(Press Corner) 제외; 피드에 섞이는 EIB·ACER 기사는 신뢰 목록에 없어 떨어짐). 통계청: 소비자물가·고용·소매·무역·GDP 같은 대표 발표만(`topic_regex`), 부문 물가지수·공급 처리표·원자료 모음 제외 |
| 경제·일 | FTC · press (consumer protection), Federal Reserve · FEDS Notes, UK CMA · Competition & Markets (R-119 A, 2026-11-05) | **FTC**(미 연방거래위원회 보도자료·소비자 보호): 연방 정부 저작물(공공영역)·출처 표시 권장이라 인용 줄(`Source: United States Federal Trade Commission, www.ftc.gov`)과 고지문, 의견 모집·기한 연장·정책 철회·위원·의장 소식·성명·최종 명령 승인·연도별 수수료 안내 제외. 요약이 보도자료 전문 수준(중앙 3,520자)이라 모델 입력을 1,500자로 줄이고(`summary_max_chars`) '소송·조치는 주장과 확정을 구분·법률·금융 조언 금지·문장을 옮기지 말 것' 지침. **FEDS Notes**(연준 연구진의 분석 글): 기존 연준 약관, '저자 견해이며 연준·이사회의 입장이 아님' 고지문·지침, 요약 앞머리에 붙는 저자 이름은 저자로만 밝힌다. **CMA**(영국 경쟁시장청): GOV.UK 방식 그대로(OGL v3.0, 보도 기사 주소만)이고 조사 착수·잠정 판단은 확정된 결정과 구분하게 한다. 세 소스 모두 기사 페이지를 읽지 않는다(`no_page_fetch`) |
| 일상·마음 | Statistics Canada · daily life | 건강 보고서·출생·출산·삶의 질 같은 주제어만(`topic_regex`), 자살·약물 과다복용·마약성 진통제·폭력·학대 주제 제외. 의학 조언 없는 통계 해설만 쓴다(원문 수치를 그대로) |
| 기술·미래 | EU Digital Strategy(AI Act·디지털서비스법 소식) | 약 주 2건이라 기술·미래 글은 드물어졌다(여러 분야를 고르게 쓰려는 운영자 확인 2026-10-26). 사이트가 요약 앞에 붙이는 "Anonymous (not verified) 날짜" 잡음은 작성 지침으로 쓰지 않게 한다. **전자신문(콘텐츠 이용에 정식 계약·사용료 필요)·AI타임스("AI학습 및 활용 금지") 는 운영자 결정(2026-10-26)으로, Ars Technica·IEEE Spectrum은 robots.txt가 AI 크롤러(ClaudeBot 등)를 막기 때문에 접근하지 않는다**(`TERMS_BLOCKED_DOMAINS`). 글감이 한 건도 안 되던 TechCrunch·The Verge와 간접 경로 Hacker News도 뺐다 |
| 기술·미래 | GOV.UK · Science & Technology | 같은 약관·규칙의 영국 정부(DSIT·AI Security Institute) 뉴스 Atom. 한 달에 서너 건이라 보충용 |
| 기술·미래 | European Commission · R&I, U.S. NSF · news (R-119 A, 2026-11-05) | **R&I**(집행위 연구·혁신): 집행위 약관·고지문·지침, 위 EMPL 과 같은 제목·태그·주소 제외, 분야 주제어(`topic_regex`: AI·양자·우주·지구 관측·데이터·클라우드 등 — 이 피드는 모든 항목의 분류 태그에 DG 이름의 'Innovation' 이 붙어 그 낱말을 넣으면 아무것도 거르지 못해 뺐다. 2026-11-05 표본 30건 중 13건이 통과). **NSF**(미 국립과학재단 뉴스): 정부 직원 저작물이라 글만 쓰고(이미지·그래픽은 허가가 필요해 쓰지 않는다는 고지문 포함) 'Podcast:' 회차 소개(표본 15건 중 8건)와 성명은 뺀다 — 근거가 한두 문장이라 한 번의 실행에서 모델에 보내 보는 후보 3건(`MAX_ATTEMPTS`)의 시도만 차지한다. 두 소스 모두 기사 페이지를 읽지 않는다(`no_page_fetch`) |

- 소스마다 `terms`(`status` — `allowed` 허용으로 읽음 / `pending` 허용이지만 채우지 못한 조건(`blocker`)이 있어 읽지 않음 / `unverified` 못 읽었거나 불명확한 기존 소스, 확인한 날짜, 근거 쪽 주소)를 적는다. `unverified`(약관 불명확 유예)는 지금 쓰는 소스가 없고(마지막이던 전자신문을 2026-10-26에 뺐다) 시험(`SourceListTest`)이 늘리지 못하게 막는다. 금지로 읽힌 매체는 소스에 두지 않고 `TERMS_BLOCKED_DOMAINS`에 올린다.
- **BBC·Guardian·Nature·MIT Technology Review·AI타임스**는 약관이 이 용도(광고가 붙는 사이트에서 RSS 제목·요약을 AI에 주어 새 글을 쓰는 것)를 금지하거나 허가가 필요하다고 읽혀 `TERMS_BLOCKED_DOMAINS`에 올렸다. 소스에도 신뢰 목록에도 없고, 실수로 신뢰 목록에 다시 들어와도 `_trusted_domain`이 거부한다(시험으로 고정). 허가를 받으면 이 목록에서 빼고 `terms`를 allowed로 적는다.
- **Ars Technica·IEEE Spectrum**은 robots.txt가 AI 관련 크롤러를 이름으로 막아(ClaudeBot·anthropic-ai·CCBot 등. 검증 A 재집계: `Disallow: /` 대상이 Ars 34개 중 AI 관련 약 30개, IEEE 33개 중 약 21개이고 IEEE는 사용자 요청형 일부를 명시 허용) 운영자 결정(2026-10-26 "AI 크롤러를 막는 사이트는 접근하지 않는 원칙")으로 같은 목록에 올렸다. 같은 날 남은 소스의 robots.txt도 읽었다: NASA는 제한이 없고, Pew는 `Content-Signal: ai-train=yes, ai-input=yes`로 이용을 명시 허용하고, 연준은 robots.txt가 없고, 전자신문은 제한이 없다(GPTBot 차단 줄은 주석 처리). UN News는 일반 봇에 이 피드 경로(`*/news/`)를 허용하지 않아 이미 보류다.
- **전자신문**은 콘텐츠 이용 안내(info.etnews.com 콘텐츠 구매 페이지)가 영리·비영리 정보서비스에 사전 협의·정식 계약을 요구하고 수집해 자체 DB를 만들면 저작권 침해이며 무단 사용에는 사용료의 30배 배상을 안내한다. 운영자 결정(2026-10-26 "계약·사용료는 '무료 자동화 기반' 취지에 맞지 않음")으로 소스·신뢰 목록에서 빼고 `TERMS_BLOCKED_DOMAINS`에 올렸다(뉴스 기사를 AI가 각색하는 방식은 어느 매체나 같은 종류의 위험이라, 출처는 약관이 재가공을 허용한 공식·공공·개방 라이선스 자료 중심으로 옮긴다). 그 출처로 이미 공개된 글 1쌍은 운영자 승인(2026-10-26 채팅)을 받아 `published: false`로 비공개 전환했다(PR #36, 삭제 없음).
- 수집 루프는 피드 주소의 호스트가 `TERMS_BLOCKED_DOMAINS`에 있는 소스를 읽지 않고(로그에 `약관상 접근하지 않는 도메인` 한 줄), 기사 주소에 공백·꺾쇠·따옴표·역슬래시·괄호·대괄호가 있으면 `UNRESOLVED`로 버린다(글의 출처 목록·인용 줄에 그대로 들어가 마크다운·HTML이 되지 않게).
- **공통 작성 지침(글 근거 보강, D-77)**: 출처가 있는 모든 글감의 프롬프트에는 소스와 상관없이 `generator.py`의 `GROUNDING_RULES` 세 줄이 붙는다(`build_post_prompt`가 '출처를 추정해 만들지 마세요' 줄 바로 뒤, 소스별 `prompt_rule` 앞에 넣는다): ① 통화·단위를 환산하거나 숫자를 반올림·추정하지 않고 요약의 수치·단위·기준 시점을 그대로 쓴다(한국어 글에서 유로를 원화로 바꾸는 것도 금지) ② 요약에 없는 평가 기준·심사 절차·일정·시행 시기·금액·예산 대비 배수·참여 국가 수·법적 효력을 쓰지 않는다(배경은 '일반적으로 …'로 일반론임을 드러내고 구체적인 수치·고유명사는 지어내지 않는다) ③ 출처에 없는 내용을 출처 기관이 말하거나 밝힌 것처럼 쓰지 않는다. 소스별 `prompt_rule`에는 그 소스 고유 조건(약관의 보증 암시 금지·링크 글자·구분 문장 등)만 남기고 같은 말을 두 곳에 적지 않는다 — 집행위원회·GOV.UK 규칙의 '요약에 없는 시행 시기·금액·법적 효력' 문장과 통계청 규칙의 '반올림·환산·추정 금지, 원인·전망 귀속 금지' 문장은 공통 지침으로 옮겼다. 수집 방식(RSS 요약, 100자 미만이면 기사 페이지의 메타 설명, 본문 전문 수집 금지)은 바꾸지 않았다 — 원문 발췌를 읽을지는 운영자 결정이다(기본값 변경 없음). 지침은 모델이 어길 수 있어 병합 뒤 새 글을 눈으로 확인한다(`docs/DEFECT_REGISTER.md` D-77·관측 체크리스트). 시험: `tests/test_prompt_grounding.py`.
- 소스별 선택 키: `citation`(글 끝 인용 한 줄의 틀 — `{title}`·`{date}`·`{url}`, 소스 약관이 정한 형식, 고지문 앞에 붙임), `exclude_title`·`exclude_link`·`exclude_tags`(제목·기사 주소·피드 분류 태그 정규식, 맞으면 `EXCLUDED`), `topic_regex`(제목·분류 태그에 맞는 말이 없으면 `OFF_TOPIC`), `no_page_fetch`, `notice`(글 끝 고지문 ko·en — `add_discovery_metadata`가 글 언어(front matter `lang`, 없으면 한글 여부)에 맞춰 붙이고 이미 있으면 다시 붙이지 않는다), `prompt_rule`(글 작성 지침에 한 줄), `display_name`(글에 보이는 출처 이름, 생략하면 `name` — 한 게시자의 피드를 분야별로 나눠 읽을 때 `name`이 달라야 해서 둔다). 피드의 `<category>`(Atom은 `term`)는 `parse_feed`가 `categories`로 읽고, 글자가 자식 요소 안에 있는 Atom `type="xhtml"` 제목·요약(통계청)도 자식까지 이어 읽는다.
- 직접 RSS 항목의 `<source>` 태그(UN News는 피드 태그라인이 들어 있다)는 게시자 표시로 쓰지 않는다 — 게시자는 기사 주소의 호스트이고 출처 이름은 소스 이름이다. 구글 뉴스 해석 코드(`google` 키, `_resolve_article_url`)는 쓰는 소스가 없지만 시험이 있어 남겨 두었다.
- **글감 소스 1차 6곳(R-119 A, 2026-11-05)**: 글감 공급 가뭄(2026-11-05 9시 슬롯이 세 번 후보 3건 전부 탈락 — 요약이 얇은 글감으로 쓴 한글 본문이 1000자에 못 미침)을 풀려고 결정 요청 R-119 의 기본값(A=1 — 답이 없으면 기본값으로 진행하고 병합이 곧 승인)에 따라 6곳을 더했다: 경제·일 — 미 FTC 보도자료(소비자 보호)·연준 FEDS Notes·영국 CMA, 기술·미래 — 집행위 R&I·미 NSF 뉴스, 사회·정책 — 집행위 EMPL. **목록 끝에 붙여** 기존 14개 소스의 순서와 정의는 그대로다(시험이 해시로 못박는다). 하지 않은 것(R-119 기본값): 건강·소비자 안전 소스(ECDC·FDA·FTC 소비자 경고)·한국 국가데이터처·미 노동부·공식 기관 밖(arXiv 등)·보충 소스(집행위 GROW·AGRI·MOVE·TAXUD·FISMA, NIST, Cedefop). 신뢰 도메인은 세 개만 늘었다 — 경제 `ftc.gov`·`www.gov.uk`(영국 CMA 한 곳을 위해서만 — 재무부·DWP·DBT 같은 정치 발표 피드를 쓰지 않는 2026-10-26 결정은 그대로), 기술 `nsf.gov`. 약관·`robots.txt` 풀이는 2026-11-04 조사 기록이고(`docs/analysis/chance-stall-2026-11-04/`), 구현 때는 피드 6곳을 각각 한 번씩만 읽어 응답·날짜 모양을 확인했다(모두 200, 날짜는 RFC 822 `pubDate` 다섯 곳과 Atom `updated` 한 곳 — 지금 `_parse_date` 가 그대로 읽어 `_parse_date` 변경은 없다). 6곳 모두 기사 페이지를 읽지 않아(`no_page_fetch`) 요청은 소스당 피드 한 번뿐이다. 한 번의 수집에서 분야별 피드 요청이 경제·일 3→6곳, 기술·미래 2→4곳, 사회·정책 2→3곳으로 늘었다(보류 UN News 제외). 새 소스가 만드는 규칙 통과 글감은 하루 합쳐 약 1.5건(FTC 0.38·FEDS 0.50·EMPL 0.21·R&I 0.18·CMA 0.12·NSF 0.11)이고 요약이 얇은 곳(R&I·EMPL·NSF·CMA)이 많아, 한글 본문 1000자를 받쳐 줄 소스는 사실상 FTC·FEDS Notes 뿐이다. 후보 순서는 같은 순번에서 기존 소스 뒤이고 증거가 150자 미만인 후보만 뒤로 가므로(기존 '근거가 한 문장뿐인 후보는 뒤로' 규칙 그대로) 두꺼운 소스가 먼저 시도된다는 보장은 없다. 한 번의 실행이 시도하는 후보는 분야를 합쳐 3건이라, 앞의 기존 후보 셋이 있으면 새 소스의 후보는 그 실행에서 시도되지 않을 수 있다. 병합 뒤 관측 항목은 `docs/DEFECT_REGISTER.md` D-88 에 있다. 시험: `tests/test_generator_sources_r119a.py`.

**Chance 분야 폴백**: 슬롯 시각마다 6개 분야를 확률 가중 추첨 순서(`editorial_lane_order`, 첫 분야는 기존 추첨과 같음)로 늘어놓고, 앞에서부터 후보가 나올 때까지 시도한다. 이 단계는 Gemini를 부르지 않아 비용은 수집 시간뿐이다. `LANE_SEARCH_BUDGET_SECONDS`(기본 480초)가 지나면 새 분야도, 분야 안의 남은 소스도 시도하지 않는다(이미 시작한 소스 하나는 끝까지 기다리므로 수집은 상한 + 약 2분 안에 끝나고, 잡 제한은 20분이다). 시도한 소스가 전부 수집 실패면 시간과 무관하게 `SOURCES_UNREACHABLE`(빨강)이다. 글이 만들어지면 이력의 `lane`과 Gemini 프롬프트에는 실제로 후보가 나온 분야가 쓰인다.

**분야 이어가기와 시도 상한(2026-11-04, D-34)**: 한 분야의 후보를 모델이 모두 건너뛰거나 본문 검증이 모두 떨어뜨려도(예전에는 `ALL_REJECTED` 로 끝났다) 같은 실행에서 다음 분야로 이어서 시도한다. `iter_candidate_lanes` 가 후보가 나온 분야를 하나씩 내보내고, 받는 쪽(`generate_blog_posts`)이 그 분야의 후보를 다 쓴 뒤에야 다음 분야를 읽는다(`collect_candidates` 는 그 첫 항목을 돌려주는 얇은 껍데기로 남았다). 한 실행에서 모델에 보내 보는 후보는 **분야를 합쳐 `MAX_ATTEMPTS`(3)건이 상한**이다(첫 분야 후보가 1건이면 다음 분야에서 2건까지). 상한에 닿으면 다음 분야는 읽지도 않고, `LANE_SEARCH_BUDGET_SECONDS`(480초)는 수집을 시작한 때부터 세므로 모델을 부르며 쓴 시간도 들어간다. 이어서 시도하면 `::notice::'기술·미래' 분야의 후보가 모두 탈락해 '과학·환경' 분야를 이어서 시도합니다.` 가 남는다(후보가 없어 건너뛴 경우의 '대체' 안내는 그대로). 정기·수동·승인 흐름이 같은 반복을 쓰고 끝맺음(정기 실행은 전부 탈락이면 `None`+경고, 수동 실행은 `RuntimeError`)과 주제 지정 실행(후보 한 건, 이어가기 없음)은 그대로다. 모델에 보내 보는 후보 수의 상한은 그대로 3건이다(후보 하나에 SDK 요청은 모델 폴백으로 최대 3번이고, 모델이 JSON 형식 지정을 거절하면 모델마다 한 번 더 나가 최대 6번까지 갈 수 있다 — 거절이 없으면 후보당 보통 1번). 첫 분야 후보가 적어 일찍 막히던 실행이 다음 분야 후보까지 쓰므로 **실행당 평균 호출 수는 늘 수 있다**(막히던 실행이 1건 → 최대 3건; 대신 글이 나오면 그 슬롯의 남은 정기 실행은 호출 없이 건너뛴다). **효과 추정**(2026-11-04 진단 숫자, 과장하지 않는다): 11-04 처럼 첫 분야에 후보가 한 건뿐이고 그것이 탈락해도 같은 실행에서 후보가 있던 다른 분야(과학·환경 8건·문화·미디어 2건·사회·정책 1건)의 후보를 2건까지 더 시도하므로 '한 건 막힘'은 풀린다. 그러나 후보 풀 자체(경제·일 0건·일상·마음 0건·기술·미래 1건 — 소스 가뭄)와, 정기 실행이 하루 평균 7.8회뿐이고 18시 창은 평균 1.2회뿐인 실행 간격 문제는 이 변경으로 풀리지 않는다(소스 보강·자동 재실행·슬롯 규칙은 운영자 결정 대기). 호출 수는 막히던 슬롯당 +1~2회 어림이다(후보 1건 → 최대 3건, 글이 나오면 이후 실행은 호출 0).

**같은 슬롯 창 안의 재시도(2026-11-04, D-34)**: 분야 추첨 시드는 날짜·슬롯·이력 길이·마지막 이력이라 같은 날 같은 슬롯의 모든 실행이 같은 분야 순서·같은 후보로 같은 실패를 되풀이했다(11-04 9시 슬롯의 10:24·12:19 실행). 시드에 실행 시각 구간(`LANE_ORDER_BUCKET_MINUTES`=10분, `editorial_lane_order(slot, history, now=None)` 의 `now` 로 시계를 넣을 수 있다)을 더해, 구간이 다른 실행은 첫 분야를 포함해 순서가 달라질 수 있다. 분야별 가중치(직전 분야 ×0.25·그 전 분야 ×0.6·최근 12편의 횟수만큼 낮춤)는 이력만 보므로 같은 분야가 연속되지 않게 하는 균형은 그대로다. 정기 실행은 GitHub 지연으로 간격이 15분~7.6시간이라 10분 구간이면 서로 다른 실행이 같은 구간에 드는 일이 거의 없다. 0 으로 두면 옛 시드로 돌아간다.

**근거가 한 문장뿐인 후보는 뒤로(2026-11-04, B)**: `pick_topic_candidates` 가 후보를 `evidence_chars`(요약에서 사이트 틀 문구 — 앞의 'Anonymous (not verified) 날짜', 뒤의 'Main link 주소'·'Related topics …' 꼬리 — 와 주소를 뺀 글자 수)로 가른다. `THIN_EVIDENCE_CHARS`(150자) 미만인 후보는 두꺼운 후보 뒤로 보낸다(탈락시키지 않고, 각 묶음 안의 순서는 그대로). 근거: 11-04 9시 슬롯을 두 번 막은 'Web Summit 2026'(EU Digital Strategy 행사 안내)은 요약이 원래 403자(모델은 앞 300자만 받음)였지만 앞 300자에서 틀 문구를 빼면 약 118자, 사실 정보는 한 문장이었다. 150자 이상인 정상 후보의 순서는 바뀌지 않고 얇은 후보만 있는 분야는 그대로(마지막 후보로) 시도한다. 요약이 100자 미만이면 기존대로 `SHORT_SUMMARY`(기사 페이지 설명을 읽어 보고도 100자 미만이면 후보에서 빠짐)이고, 이 기준은 그 위(100~149자, 틀 문구를 빼면 150자 미만이 되는 요약)를 뒤로 미룰 뿐이라 둘은 겹치지 않는다. 한계: 같은 분야 안에서만 순서를 바꾼다(분야 사이는 추첨 순서 그대로). 틀 문구 목록은 진단에서 본 EU Digital Strategy 한 곳의 모양이라 다른 소스의 틀 문구는 모른다 — 그 소스는 글자 수 그대로 센다.

**모델에 넘기는 근거 늘리기(2026-11-04, C)**: `parse_feed` 가 요약을 `SUMMARY_MAX_CHARS`(1,800자)까지 남긴다(예전 300자). 소스에 `summary_max_chars` 를 적으면 그 소스만 그 값을 쓴다. **약관 점검**(`NEWS_SOURCES` 의 `terms` 기록 기준 — 사이트 약관 원문은 이번에 다시 읽지 않았다): 읽는 소스는 모두 `allowed` 이고 조건은 출처 표시·변경 표시·보증 암시 금지·AI 이용 안내(NASA)라서 피드가 이미 주는 글을 모델에 넘기는 양의 제한은 기록에 없다 — 그래서 소스별 고정은 쓰지 않았다(보류 소스 UN News 는 읽지 않는다). 예외 하나: 2026-11-05(R-119 A)에 더한 미 FTC 보도자료는 요약이 보도자료 전문 수준(중앙 3,520자, 최대 8,408자)이라 약관 때문이 아니라 원문 문장을 베끼지 않게 `summary_max_chars` 를 1,500자로 고정했다(다른 소스는 그대로 기본값 — 시험이 값까지 못박는다). 새 요청은 없다(같은 피드 응답을 덜 자를 뿐). 진단(2026-11-04 14:49) 기준 영향: EU Digital Strategy 요약(항목당 403~3,052자, 중앙 1,668자)은 최대 1,800자까지, NASA 6건 중 4건(374~405자)과 통계청 일부(최대 796자)는 전부 들어가고, Pew(중앙 156자)·GOV.UK·연준·집행위원회 소식은 원래 짧아 그대로다. NASA 피드에는 `content:encoded`(본문 칸)가 따로 있지만 `description` 만 읽는 것은 그대로다(본문 칸 사용은 별도 결정). **프롬프트 길이**(실측): 요약이 없으면 약 11,650자(편집 템플릿 6,591자 포함), 300자 요약이면 11,984자, 1,800자 요약이면 13,484자 — 호출당 최대 +1,500자다. 영문 4자당 토큰 하나로 어림하면 입력 +400 토큰 안팎(한국어 비중이 큰 전체 프롬프트의 5% 안팎, 어림)이고 한 실행의 후보가 최대 3건이라 무료 한도에 주는 영향은 작다. 원문을 그대로 옮기지 않게 하는 장치(프롬프트의 '문장을 그대로 옮기지 마세요'와 `GROUNDING_RULES`)는 그대로이고, 글과 원문이 길게 겹치는지 재는 검사는 아직 없다(품질 개선안의 5단계 후보) — 입력이 길어져 위험이 느는 자리라 병합 뒤 새 글을 눈으로 확인한다. 피드 글은 데이터(AGENTS 규칙 3)로 같은 구획에 들어가며 태그를 걷고 한 줄로 접는다.

**후보 탈락 사유 공개 주석(2026-11-04, F)**: 후보가 하나라도 탈락한 실행은 후보별 기록(`report["rejects"]`: 분야·제목 앞 40자·종류·사유 앞 80자)을 만든다. 종류: ① 모델이 `skip: true` 를 돌려줌(사유 `reason` 앞 80자) ② 응답 형식 오류(예외 이름과 고정 문구만 — 모델이 쓴 글 조각은 싣지 않는다) ③ 생성 제목이 기존 글과 비슷(유사도 값) ④ 본문 검증 탈락(분량 글자 수·원문 링크 등 사유 문구). **모두 탈락(`ALL_REJECTED`)이면 `::warning::후보 N건이 모두 탈락했습니다(분야 …곳(…) · 후보 N건 시도 · Gemini 호출 N회(실패 K회) · 종류별 개수) — [분야] 제목 → 종류: 사유 …` 한 줄**을 남기고(정기·수동 모두 — 수동은 이어서 `RuntimeError`), 탈락 뒤에 글을 만들었으면 같은 모양의 `::notice::앞선 후보 N건이 탈락한 뒤 M번째 후보로 글을 만들었습니다(…)` 한 줄을 남긴다. 실행 요약에는 '후보별 탈락 사유' 목록이 붙는다(예외로 끝나는 수동·주제 지정 실행은 `finish_run` 의 요약을 못 쓰므로 '후보 탈락 사유' 블록만 따로 남긴다). 이 줄은 로그인 없이 공개 REST(`check-runs/<job>/annotations`)로 읽힌다 — 모델 skip·분량 미달·형식 오류 중 무엇이 주된 탈락 이유인지 처음으로 가려 볼 수 있다. **소독**: 모델·피드가 만든 글이라 기록을 만들 때 비밀 모양(키·토큰)과 이 실행의 Gemini 키를 먼저 가리고(`_scrub`) URL 의 질의·조각을 떼고 한 줄로 접은(`_one_line`: 개행 제거, 줄머리 `::`·`##[` 무력화) 뒤 앞 글자만 남기며, 한 줄은 3,500자 안이다.

**응답 형식과 호출 시간 상한(2026-11-04, E, D-66)**: `call_gemini_with_fallback` 의 SDK 호출은 ① `config={"response_mime_type": "application/json"}` 로 JSON 응답을 요청한다(`google-genai` SDK 문서가 JSON 출력 예시로 쓰는 필드이고 `config` 는 딕셔너리로도 받는다). SDK 의 `generate_content` 가 `config` 를 받을 때만 건다(시그니처로 확인 — 받지 않는 낡은 SDK·가짜에는 옛 호출 그대로). 모델이 형식 지정 자체를 거절하는 400(문구에 mime·JSON 모드)이면 같은 모델을 지정 없이 한 번 더 부르고, 그 거절된 호출도 호출 수·요청 기록(`[GEMINI]` 줄)에 센다 — 모델이 이 설정을 못 받아도 글 만들기가 통째로 멈추지 않게 한 안전장치다. 프롬프트·본문 검증 기준은 그대로다. ② `pipeline/llm.py` 의 `_run_with_timeout` 으로 호출 하나에 `GEMINI_CALL_TIMEOUT_SECONDS`(=`CALL_TIMEOUT_SECONDS`, 120초) 상한을 건다. 이 엔진의 정상 호출(한·영 글 한 쌍)은 30~90초(D-66 관측, 진단 33·56초)라 120초는 정상 응답을 자르지 않는 선이고, 11-01 18:44 실행처럼 호출이 매달려 20분 제한에 걸려 슬롯이 사라지는 일을 막는다. 넘으면 그 모델은 실패(`CallTimeout`)로 세어 다음 모델로 넘어가고 모두 실패하면 지금처럼 `RuntimeError`(빨강)다. 멈춘 모델을 다음 후보 호출에서 뒤로 미루지는 않는다(Blogger 호출 객체와 다름).

**글 머리말(front matter)은 모델이 쓴 줄을 믿지 않는다(D-80)**: `validate_post_data`가 응답에서 머리말과 본문을 견고하게 가른 뒤(BOM·앞 공백·CRLF·`------`·여는 울타리 두 번·머리말 두 번·본문 앞의 `---` 줄을 걷어낸다) 모델이 쓴 머리말이 엄격 검사(첫 줄과 닫는 줄이 정확히 `---`, 한 줄 한 키, 키 중복 없음, 값이 안전한 모양, `title`은 한 줄 JSON 문자열, `layout` 줄이 있으면 정확히 post, YAML이 읽지 못하는 글자와 줄바꿈으로 읽는 U+0085·U+2028·U+2029가 없음)를 통과할 때만 그 줄을 보존하고, 아니면 구조화된 값(제목·분야·태그)으로 머리말을 처음부터 다시 쓴다(로그에 사유 한 줄). 우리가 쓰는 JSON 한 줄(제목·분야·태그와 엔진이 더하는 설명·출처 줄)에서는 U+0085·U+2028·U+2029를 `\uXXXX`로 이스케이프해 글자를 그대로 보존한다. 설명·출처 줄까지 더한 최종 글은 `front_matter_problems`(PyYAML 없이 정규식·JSON)로 한 번 더 검사해 문제가 있으면 그 후보를 거절한다. 한 줄 목록(`tags: [a, b]`)을 보는 정규식은 평문 항목이 공백으로 끝나지 못하고 `?`를 품지 못하며 큰따옴표 항목은 JSON이 아는 이스케이프만 쓴다(되돌아가기가 항목 수의 지수로 늘지 않게, 그리고 PyYAML·libyaml이 읽지 못하는 목록을 받아들이지 않게 — N1·N2). 저장소의 실제 글 전체는 `tests/test_posts_front_matter.py`가 같은 규칙으로 지킨다. **바이트 동일의 범위**: 머리말이 없는 응답과, 모델 머리말이 위 엄격 검사를 통과하는 LF 응답의 출력은 옛 함수와 바이트 단위로 같다. 그 밖은 일부러 다르다 — 따옴표 없는 `title`·post가 아닌 `layout`·평문 목록 항목의 `?`·날 U+0085/2028/2029는 머리말을 구조화된 값(`json.dumps` 한 줄 제목 등)으로 다시 쓰고(모델이 쓴 `date`·`published` 같은 다른 줄도 함께 버려진다), CRLF 응답은 머리말 줄 끝의 CR이 사라진다. **한계**: 머리말을 `yaml` 코드 블록으로 감싼 응답은 머리말 없는 응답으로 보아 코드 블록이 본문 앞에 남는다 — 그 안의 `layout:` 같은 줄이 본문 앞 세 줄(빈 줄 제외)에 있으면 최종 검사가 그 후보를 거절하고 그보다 뒤에 있으면 보지 못한다. `published`·`permalink` 같은 다른 Jekyll 키는 모양이 안전하면 그대로 믿는다(키 허용 목록은 두지 않았다).

후보 하나가 탈락해도 실행은 계속된다: Gemini가 만든 본문이 검증(한국어 1000자·영어 1500자 이상, 검증된 원문 링크 인용)이나 머리말 최종 검사에 못 미치거나 JSON을 못 맞추면 그 후보만 탈락시키고(이미지를 고르기 전에 검사하므로 Unsplash 호출을 쓰지 않는다) 다음 후보를 시도한다(한 실행에 분야를 합쳐 최대 `MAX_ATTEMPTS`=3건 — 첫 분야의 후보가 모두 탈락하면 다음 분야로 이어서, 위 '분야 이어가기와 시도 상한'). 예전에는 첫 후보의 본문이 얇으면 실행 전체가 빨강으로 끝났다(D-36). 모든 모델이 실패하는 Gemini 장애는 그대로 빨강이다. 실행 요약에는 후보 탈락(본문 검증·응답 형식) 건수와 사유(후보별 탈락 사유 목록은 위 '후보 탈락 사유 공개 주석'), Gemini 모델 호출 횟수(`- Gemini 호출: N회(실패 K회)`, 무료 한도를 나눠 쓰기 위한 측정값)를 남긴다.

**Gemini 호출 기록**(`pipeline/llm.py`의 `CallLog`, 무료 한도 측정용): 무료 한도는 키가 아니라 프로젝트 단위라 Chance·Blogger·이슈 수정·수동 실행이 한 통을 나눠 쓰고, 실제 소비는 AI Studio 사용량 화면에서만 보인다. 그래서 세 실행기(Blogger `pipeline/run.py`·이슈 수정 `pipeline/edits/runner.py`·Chance `generator.py`)가 같은 기록 장치로 **요청 한 번마다** 로그 한 줄을 남긴다: `[GEMINI] label=<블로그 키·chance·issue-edit> purpose=<generate·topic-expansion·patch·image-queries·post> model=<요청 모델> result=<ok·429·5xx·empty·other> sec=<소요 초> served=<응답의 modelVersion> tokens=in:·out:·total: detail=<실패 사유>`. 실패 사유(`detail`)는 예외의 코드·상태와 구글 오류 본문의 한도 구분 필드(`quotaId`·`retryDelay`·`quotaMetric`)를 앞에 두고, 비밀을 먼저 가린 뒤(비밀 패턴, 구글 오류 본문의 프로젝트 번호 `project_number:…`·`projects/…`, 이 실행의 Gemini 키를 글자 그대로) 한 줄로 접어 600자까지 남긴다(예전에는 200~300자에서 잘려 일 한도와 분 한도를 가르는 필드와 재시도 대기 시간이 사라졌다). 실제 429는 한도 위반이 3개까지 나오므로(분당 토큰 → 분당 요청 → 일 요청 순으로 보고됨) 필드 순서는 일 한도 id(`…PerDay…`) → 재시도 대기(`retryDelay`) → 나머지 id → 지표이고 키마다 5개까지 보인다 — 그래서 Blogger의 600자 줄과 이슈 수정의 300자 줄 모두에 일 한도 id와 재시도 대기가 남는다. 이슈 수정 러너는 로그 정책(`ISSUE_EDITS.md` §4-1)에 맞춰 이 줄에도 `issue=#N author=…` 머리를 달고 300자로 자르며(코드·상태·`quotaId`·`retryDelay`는 그 안에 들어온다), AI를 부르지 않은 처리는 로그 줄을 늘리지 않고 실행 요약에만 `Gemini 호출: 0회`를 남긴다. 실행 요약에는 `Gemini 호출: N회(실패 K회)`(Chance·Blogger·이슈 수정이 같은 형식, 호출이 없던 실행도 `0회`로 적는다 — 줄이 없으면 '호출 안 함'과 '이 기능이 없는 옛 요약'을 구분할 수 없다)와, 값이 있는 것만 골라 실패 종류별 횟수·요청 모델→응답 모델·토큰 합계·용도별 횟수(용도가 둘 이상일 때)를 접어 쓴다. 모든 모델이 실패해 예외로 끝난 실행(Blogger `LLM_FAILED`·`EXPAND_FAILED`, Chance 예외 요약)에서도 호출 수가 요약에서 사라지지 않는다. Chance 요약에는 마지막으로 관측한 Unsplash 응답 헤더 `X-Ratelimit-Remaining`(시간당 남은 호출)도 한 줄 넣는다(헤더가 없으면 줄을 만들지 않는다). 기록은 **측정 전용**이다: 호출·재시도·폴백·반환값·예외는 그대로이고(기록하다 오류가 나도 — 응답·오류 객체의 깨진 속성, 막힌 로그 출력 — 호출 결과는 그대로이고 기록만 줄어든다. Ctrl+C·종료 신호는 그대로 지나간다), 기록은 메모리와 로그·요약에만 남으며 장부 파일·커밋은 만들지 않는다(하루 단위 장부와 예비 한도는 쿼터 거버너 후속 작업). 429를 일 한도와 분 한도로 가르는 규칙과 재시도 변경은 실제 429 본문을 로그로 모은 뒤의 별도 작업이다(공식 문서의 오류 코드 표는 다른 API용이라 그대로 가정하지 않는다). 기록한 수가 서버가 세는 요청 수와 같다는 보장은 없으므로 AI Studio 사용량 화면과 대조해 확인한다. **호출 시간 상한(D-83, 2026-10-29)**: 블로그 파이프라인(`pipeline/llm.py`)의 호출은 하나마다 120초(`CALL_TIMEOUT_SECONDS`)를 넘기면 `CallTimeout` 으로 끊는다(호출을 데몬 스레드에서 돌려 SDK 버전·단위에 기대지 않는다). 시간 상한을 넘긴 모델은 같은 모델로 다시 부르지 않고 바로 다음 모델로 넘어가며, 그 호출 객체의 다음 호출에서는 맨 뒤로 보낸다(같은 실행의 글 생성 → 대표 사진 검색어 두 번째 호출이 같은 모델에서 또 멈추지 않게). 이것은 기록이 아니라 **호출 동작의 변경**이다(일시 오류 재시도·모델 목록·재시도 횟수는 그대로이고 목록 안에서 순서만 뒤로 미룬다 — 비용 상한 G-L5 와의 관계는 `WORKLOG.md` 2026-10-29 D-83 항목). Chance 엔진(`generator.py`)에도 같은 장치를 쓴다(D-66, 2026-11-04 — 위 '응답 형식과 호출 시간 상한').

**Gemini 한도 확인 요령(비개발자용, 다섯 줄)**
1. 어디를 보나: Actions 실행 화면의 요약 맨 위 `Gemini 호출: N회(실패 K회)`, 그리고 단계 로그에서 `[GEMINI]`를 검색하면 요청 한 번마다 한 줄이 나온다(`result=429`면 한도 초과).
2. `quotaId=…PerDay…`가 보이면 **하루 한도**, `…PerMinute…`면 분당 한도다. `retryDelay=…s`는 구글이 알려 준 재시도 대기 시간이다.
3. `served=`는 구글이 실제로 답한 모델이다. 요청한 `model=`과 다르면 폐기된 모델 이름이 다른 모델로 연결된 것이다.
4. 실제 사용량은 AI Studio 사용량 화면(429 본문에도 안내되는 https://ai.dev/usage?tab=rate-limit)에서만 정확히 보인다. 이 저장소의 숫자는 참고용이라 병합 일주일 뒤 하루 단위로 대조한다 — AI Studio 숫자가 우리 숫자의 배수로 나오면 SDK 자체 재시도가 요청을 더 보내고 있다는 신호다(공식 문서들이 SDK 재시도에 대해 서로 다르게 말해 아직 확정하지 못했다).
5. 하루 한도는 한국 날짜가 아니라 미국 태평양 시간 자정(한국 시각 오후 4~5시, 서머타임에 따라)에 풀린다. 그래서 한국 날짜가 바뀌어도 한도가 그대로일 수 있고, 이 저장소의 날짜(한국 시각)로 센 숫자와 AI Studio의 하루 숫자는 칸이 어긋난다.

임시 조치이며 알려진 부작용이 있다: 비기술 분야가 계속 비면 글은 사실상 기술·미래 분야에서만 나온다. 2026-10-26 출처 개편이 구글 뉴스 소스를 약관상 쓸 수 있는 직접 RSS로 바꿔 과학·문화에 후보를 만들 수 있게 했다 — 사회·정책은 UN News가 보류 중이지만 집행위원회 소식·캐나다 통계청이 후보를 낸다(아래 '**Chance 소스와 약관 점검**'). 2026-10-26 해외 소스 추가(#35)로 경제·일·사회·정책·일상·마음에도 읽는 소스가 생겼지만(D-62), 주말·월요일 아침에는 공공기관 발표가 적어 분야가 비는 일이 남아 폴백은 그대로 둔다. 콘텐츠 전략 작업(운영자 요청서 3번, 저장소 밖 문서)이 주제 선정을 개편하면서 이 폴백을 대체하거나 정리한다.

### 4-1-1. 최소 품질 Gate와 그림자 실행 (`pipeline/quality_gate.py`·`pipeline/shadow_run.py`, 2026-11-09)

운영자가 정한 제한 재개 순서(정지 유지 → 최소 품질 Gate → 그림자 모드 검증 → `publish_flow: pr` 검증 → 하루 최대 1편 PR → 사람 승인 후 공개)의 앞 두 단계다. 규칙 정의·설정값·출력 형식·한계는 [`QUALITY_GATE.md`](./QUALITY_GATE.md)에 있다.

| 모듈 | 역할 | 입출력 |
|------|------|--------|
| `pipeline/quality_gate.py` | 후보 글을 규칙 8가지(QG1 숫자 충실 — 숫자 종류별 대조 · QG2 인용·직함 · QG3 출처 링크와 진짜 본문 분량 — 출처 목록은 글 끝쪽의 '표지 + 링크 + 짧은 꼬리'일 때만 자른다 · QG4 건강 위험 — HEALTH·ASSERT·CLAIM · QG5 행사·회사 · QG6 제목·본문 일치 · QG7 원문 재사용 · QG8 번역 복제)로 평가해 보류 사유 목록을 낸다. 근거 텍스트는 `evidence_text()` 한 함수로만 읽고, `languages` 값 검증은 `normalize_languages()` 한 함수가 정의한다 | **없음**(순수 함수 — 프로필·이력·시계는 부르는 쪽이 넘긴다) |
| `pipeline/shadow_run.py` | 환경 변수 `SHADOW_RUN` 이 켜짐 값(`1` 등)일 때만 도는 읽기 전용 실행. 후보 `SHADOW_COUNT`건을 일반 실행과 같은 함수로 만들어 검증·Gate 를 돌리고 `SHADOW_OUT` 아래에만 결과를 쓴다. 쓰기·git·gh 를 코드로 막는다 | `SHADOW_OUT` 아래 파일뿐 |
| `pipeline/registry.py` | `quality_gate`·`languages` 값 검증과 `chance_settings()` 읽기 | 레지스트리 읽기 |
| `generator.py` | 후보 검증 칸(`check_final_front_matter` 바로 뒤, 같은 `try`)에서 Gate 를 **한 곳**에서 부른다(`quality_gate: hold` 일 때만). `languages: ["ko"]` 면 영문을 빼고, `SHADOW_RUN` 이 켜짐 값(`1`·`true`·`yes`·`on`·`enabled`)이면 정지 검사를 건너뛰어 읽기 전용 경로로 넘기며, 켜짐·꺼짐 어느 쪽도 아닌 값은 거절한다(종료 2) | — |
| `pipeline/drafts.py`·`draft_flow.py` | 글 파일이 하나인 국문 전용 초안도 올리고 PR 을 다시 연다(글 경로 1개 또는 2개) | git·GitHub(기존과 같음) |

**기본값에서 이전과 같다**: `quality_gate` 가 없거나 `off`, `languages` 가 `["ko","en"]`, `SHADOW_RUN` 이 없으면 Gate 를 부르지 않고 프롬프트·검증·파일·이력·실행 요약·승인 PR 이 옛 코드와 바이트까지 같다(13개 시나리오 × 레지스트리 변형 4가지 = 52쌍을 옛 코드와 견준 증거와 해시 시험은 [`QUALITY_GATE.md`](./QUALITY_GATE.md) §8).

**그림자 실행의 안전선**: 정지 변수는 건드리지 않는다. `SHADOW_RUN` 이 켜짐 값일 때만 `_pause_on()` 이 False 를 돌려주고 `main()` 이 곧바로 읽기 전용 경로로 넘긴다(일반 실행 경로로 내려가지 않는다). 모르는 `SHADOW_RUN` 값은 꺼짐으로 읽지 않고 거절한다. 저장소 파일·git·gh·승인 흐름에는 어떤 쓰기도 하지 않고(감사 훅이 `SHADOW_OUT` 밖의 쓰기를 어느 길이든 막는다) 결과는 저장소 밖 임시 폴더 `SHADOW_OUT` 아래에만 쓴다. 오프라인 측정 도구에는 연결하지 않는다.

**`main()` 의 순서(병합 때 지킨다)**: 모르는 `SHADOW_RUN` 값 거절 → 정지 검사 → 그림자 분기 → (제한 재개 잠금 가드) → 일반 실행. 그림자 분기는 읽기 전용이라 잠금 대상이 아니므로 가드보다 **앞**이다. 자세한 병합 메모는 [`QUALITY_GATE.md`](./QUALITY_GATE.md) §10.

## 4-2. 워치독 규칙과 알림 방식

워치독(`watchdog.yml`)은 하루 2회(UTC 03:30·15:30 = 한국시간 12:30·00:30, GitHub 예약 실행은 몇 시간 늦게 돌 수 있다) 이력·마지막 글 커밋·최근 실행 결과를 보고 **사람이 개입해야 하는 상황만** GitHub 이슈로 알린다. 규칙은 `pipeline/health.py`(순수 함수), 입출력은 `scripts/watchdog.py`. 기준값은 `pipeline/blogs.json`의 블로그별 `health`(Chance는 `max_gap_hours` 36). **제한 재개 잠금(§4-9)이 켜진 뒤의 Chance 는 주 단위 기준**으로 본다(`STALE` 허용 시간이 설정값 + 7일, `NO_POSTS_DAY` 없음 — 표 아래 '주 단위 기준').

| 코드 | 수준 | 조건 |
|------|------|------|
| `STALE` | 심각 | 마지막 활동(글 파일이 **추가된** 커밋 시각 또는 이력) 이후 `max_gap_hours` 초과. 초안 패키지 채널(`mode: package`)은 열린 `초안` 이슈가 3건 이상이라 러너가 새 초안을 이력 없이 건너뛰는 동안에도 이 코드가 울린다 — 멈춘 것이 아니라 운영자의 발행·정리를 기다리는 것일 수 있어 문구에 원인 후보와 푸는 법을 덧붙였다(`PACKAGE_STALE_HINT`, D-86. 분류·심각도는 그대로). **주 단위 기준**(제한 재개 잠금이 켜진 Chance): 허용 시간이 `max_gap_hours` + 7일(36 → 204시간)이고 문구에 '주 단위 기준(상한 N편)'이 붙는다 |
| `NO_ACTIVITY` | 경고 | 발행·초안 기록이 전혀 없음 |
| `NO_POSTS_DAY` | 경고 / 심각 | mode auto: 닫힌 한국시간 하루 기준 어제 새 글 0건이면 경고, 그제도 0건이면 심각(오늘 새 글이 나왔으면 회복. `STALE`이 울리면 중복 알림 안 함). 주 단위 기준(제한 재개 잠금이 켜진 Chance)에서는 울리지 않는다 |
| `DRAFT_WAITING` | 경고 | 승인 흐름(`publish_flow: pr`) 블로그에서 열린 초안 PR(이 저장소의 `ai/draft/…` 브랜치)이 있는 동안 위 `STALE`·`NO_POSTS_DAY`를 이것으로 **바꾼다**: 새 글이 안 나온 것은 멈춤이 아니라 승인 대기이기 때문이다(대기 N건·가장 오래된 N일 전, 병합하면 공개·닫으면 폐기, 오래 두면 글감이 낡는다는 안내). 초안 PR 이 없거나 목록을 읽지 못하면 바꾸지 않아 `STALE`이 그대로 울린다(§4-4). **단 `STALE`이 울리는데 열린 초안이 72시간(3일, `health.DRAFT_STALL_HOURS`) 이상 방치됐거나 대기 시간을 알 수 없으면(하나라도 시각을 읽지 못하면 포함) `STALE`을 경고(심각이 아님)로 함께 남긴다**(R2-2, 2026-11-09) — 초안이 오래 열려 있는데 그 뒤 새 초안도 병합도 허용 시간 넘게 없으면 승인 대기만으로는 설명이 안 되고 생성이 정말 멈췄을 수 있어서다. 이유: ① `STALE`은 마지막 활동(새 초안을 만든 시각 또는 병합 시각)이 `max_gap_hours`(Chance 36시간)를 넘을 때만 울리므로 어린 초안(72시간 미만)이 있으면 새 초안이 안 나온 시간이 아직 3일을 못 채운 것이다 ② 72시간은 확인 필요 모음이 초안을 '3일 넘게 대기'로 보는 기준(`DRAFT_STALE_DAYS`)과 같은 3일이다(경계만 다르다: 이 점검은 정확히 72시간부터 '이상', 모음은 3일을 넘어야 '넘게' — 72.000시간인 한 순간만 갈린다). `STALE` 문구는 대기 시간을 알면 '3일 넘게 대기 중', 모르면 '얼마나 기다렸는지 알 수 없고'라고 쓴다 ③ 승인 대기 때문에 새 초안이 안 생기는 것(열린 초안 상한 등)일 수도 있어 심각이 아니라 경고로 둔다. `NO_POSTS_DAY`는 예전처럼 `DRAFT_WAITING`으로만 바뀐다(최근 초안이 있다는 뜻이라 생성이 멈춘 신호가 아니다) |
| `FAIL_STREAK` / `REJECT_STREAK` | 심각 / 경고 | 최근 N회 연속 실패 / 5회 연속 게이트 탈락 |
| `UNPUBLISHED` | 경고 | mode auto인데 가장 최근 실행이 게시 없이 저장소 초안만 남김(이력의 사유를 인용). 게시 대상인데 게시 시크릿이 없으면 종료 2로 빨강이라 지금은 새로 생기지 않는다. `mode: draft`의 `draft_uploaded`(Blogger 초안함에 올림)는 게시 없는 초안이 아니라 '글이 나온 날'로 센다 |
| `PAGES_NOT_DEPLOYED` | 심각 | 글 커밋 뒤 30분(+시계 오차 여유 120초)이 지났는데 main 브랜치의 성공한 사이트 배포 실행이 없음 |
| `PAGES_FAILED` | 경고 | 가장 최근 사이트 배포 실행이 실패 |
| `RUN_FAIL_STREAK` | 심각 | 워크플로가 최근 N회 연속 실패 |

`DRAFT_WAITING`을 가리려면 열린 PR 목록을 읽어야 해서 `watchdog.yml`에 `pull-requests: read` 권한을 더했다(읽기 전용). 승인 흐름이 아닌 블로그(지금은 Chance 만 승인 흐름이라 그 밖은 모두)에서는 PR 목록을 읽지 않는다.

**주 단위 기준 — 제한 재개 잠금 아래의 Chance(결함 D-169 해소, D-220–D-224)**: 잠금(§4-9)이 주 1–2편만 만들게 하므로 글이 며칠 없는 것이 정상이다. 하루 한 편에 가깝던 때의 기준(`STALE` 36시간·`NO_POSTS_DAY`)을 그대로 두면 켠 직후부터 정상 운영 중에도 거짓 경보가 쌓인다. 그래서 `evaluate` 에 선택 키워드 `weekly_cap`(기본 `None` = 이전과 같음)을 더했고, `scripts/watchdog.py` 의 `chance_weekly_cap` 이 **잠금이 켜져 있고 잠금 키가 잘못 적혀 있지 않고 규칙을 어기지 않고 `chance.limits.max_posts_per_week` 가 1 이상 정수일 때만, Chance 에만** 그 값을 넘긴다(잠금 가드와 같은 `publish_lock` 의 읽기 함수). 주 단위 모드에서는 ① `STALE` 허용 시간 = 설정값(`max_gap_hours`) + `WEEK_WINDOW_DAYS`(7일) × 24시간(Chance 36 → 204시간) ② `NO_POSTS_DAY` 없음 — 나머지 검사와 `DRAFT_WAITING` 변환(새 허용 시간 기준으로 `STALE` 이 울릴 때만)은 그대로다. 잠금이 꺼져 있거나 상한이 없거나 키·규칙에 문제가 있거나 레지스트리를 읽지 못하면 이전 기준 그대로다(출력이 바이트까지 같다 — 경보가 더 울리는 쪽이 안전한 쪽). 실행 로그에는 주 단위로 점검할 때만 `[참고] chance: 주 단위 기준으로 점검합니다…` 한 줄이 남는다. 레지스트리 값(`health.max_gap_hours` 포함)과 워크플로는 바꾸지 않았다. 시험: `tests/test_health_weekly.py`(평가 규칙·꺼진 상태 지문·두 달 흉내)·`tests/test_watchdog_weekly.py`(어느 레지스트리에서 주 단위로 보는가·배선)·`tests/test_watchdog_weekly_docs.py`(문서 표류 방지). 근거·고르지 않은 대안·한계: [`PUBLISH_PATHS.md`](./PUBLISH_PATHS.md) §7-22.

알림 방식: (블로그, 코드)마다 이슈 하나를 유지한다. 저장소 소유자를 담당자로 지정하고 본문에 @멘션하며, 열려 있는 동안 본문을 최신 내용으로 갱신하고, 심각 건이 48시간 지나도 풀리지 않으면 코멘트로 다시 알린다. 조건이 풀리거나 다른 알림으로 대체되면 자동으로 닫는다. 한 실행에서 새로 만드는 이슈는 5건까지(심각 건 먼저). 이 실행(워크플로)은 **이번에 새로 생긴 심각 건이 있을 때만 빨강(종료 1)**이 되어 Actions 실패 알림도 가고, 이미 알린 심각 건이 이어지는 동안은 초록이다. `PIPELINE_PAUSE`가 켜져 있으면 알림을 만들지 않는다. 글 파일 추가 판정은 git 이력이 필요해 워크플로가 `fetch-depth: 0`으로 받아야 한다(얕은 복제면 경고를 내고 이력 파일로만 판단한다).

### 4-2-1. 초안 모델과 초안 현황 (2026-10-27, 작업요청서 5 PR-B)

사람이 발행해야 하는 글(티스토리·네이버 초안 패키지, Chance 승인 흐름, Blogger 초안함)의 대기 상태를 한 약속으로 센다. **초안 1건 = GitHub 이슈 1개 또는 PR 1개**, 라벨 `초안`(대기) + `채널:<채널 라벨>`(채널 라벨은 레지스트리 `channel.label`과 같은 글자), 쓰지 않을 초안은 라벨 `폐기` 또는 닫기(닫기 = 발행 완료 또는 폐기). 초안을 만드는 쪽(작업 C·E)이 이 라벨을 붙이고, `[공통] 확인 필요 모음`이 읽어 본문 맨 위의 **초안 현황** 표(채널 | 대기 초안 | 가장 오래된 | 최신 초안)와 항목(열린 초안 이슈·PR이 새로 생기면 action — 코멘트 알림, 3일 넘으면 check)을 만든다. 초안 PR은 한 줄만 남긴다: 검사·병합 상태가 무엇이든(저장소 기본 토큰이 연 PR은 검사가 돌지 않아 `검사 결과 없음`이 되기 쉽다) 열린 PR 줄을 항상 빼고 초안 항목 하나(`draft:<번호>:wait`·`stale`)가 알린다 — 상태가 바뀔 때마다 id 가 달라져 알림이 되풀이되던 것을 없앴다(R2, 2026-11-09). 충돌·검사 실패는 그 줄의 설명 문구로만 알린다. Blogger는 이력의 `draft_uploaded`(최근 14일) 중 블로그 공개 주소에서 아직 보이지 않는 글을 센다(공개 주소를 읽지 못하면 `조회 실패`, 공개 주소를 확인하지 않고 센 값만 `N (대략)` 으로 표시한다). 레지스트리에 `publish_flow: pr`(작업 E)이 있는 Chance는 열린 초안 PR 수, 없거나 `direct`면 `자동 공개`다. 규칙(`pipeline/inbox.py`)·읽기와 라벨 만들기(`scripts/ops_inbox.py`)·갱신 트리거(`ops-inbox.yml`의 `issues`·`pull_request`)의 상세와 한계(기본 토큰이 만든 이벤트는 워크플로를 시작시키지 않음)는 [`OPS_INBOX.md`](./OPS_INBOX.md) §3-1·§5.

**초안 생성 직후 연결**(Chance 승인 흐름은 R2, 2026-11-09 에 이었다. 티스토리·네이버 초안 패키지도 **2026-12-30 운영자 확정으로 이었다** — 다만 `pipeline/run.py` 의 패키지 경로는 텔레그램을 직접 부르지 않고(`naver.yml`·`tistory.yml` 에 텔레그램 시크릿이 없다) 2시간마다 도는 확인 모음 점검이 대신한다: 새 초안 이슈가 `draft:<번호>:wait` 새 해야 할 일로 보이면 PR 초안과 같은 `notify_draft_waiting()` 으로 `📝 발행 대기 — 네이버·티스토리: 제목 → GitHub 이슈 #N 를 열어 본문을 복사해 붙여넣고 발행하세요` 를 한 건씩 보내고 일반 `📌 확인 필요 모음` 통에서는 그 줄을 뺀다. 문구는 글을 공개했다는 뜻이 아니라 초안이 준비돼 발행을 기다린다는 뜻이고, 예약 틱이라 최대 약 2시간(GitHub 가 늦추면 더) 늦을 수 있다. 워크플로에 텔레그램 두 시크릿을 넘겨 생성 직후 바로 보내는 길은 별도 변경이다). Chance 승인 PR 은 만들어진 **직후** ① `pipeline/draft_flow.py` 가 PR 과 라벨을 붙인 다음(라벨이 안 붙었으면 모음이 그 PR 을 알아보지 못해 부르지 않고 경고만 남긴다 — §4-4 '실패 안전') `ops-inbox.yml` 을 수동 실행 이벤트(`workflow_dispatch`)로 REST 를 통해 불러 현황판을 바로 갱신하고(기본 토큰이 만든 이슈·PR 은 이벤트 트리거를 일으키지 못한다 — 워크플로 파일은 바꾸지 않았고 `chanceblog.yml` 의 `actions: write` 권한을 쓴다) ② 그 점검이 새 초안 PR 을 알아보면 `notify_draft_waiting()`(§4-5)으로 휴대폰에 `📝 발행 대기`를 한 건씩 보낸다(일반 `📌 확인 필요` 통에서는 그 초안을 뺀다 — 같은 초안이 텔레그램에 두 번 가지 않게. 한 번의 점검에서 따로 보내는 것은 3건까지이고 나머지는 일반 통의 줄로 간다). 승인 흐름에서는 새 글 알림 단계가 돌지 않는다 — 글을 main 에 커밋하지 않아서다(경로별 알림은 §4-5 의 표). 요청이 실패하면 경고만 남고(초안·PR·종료 코드는 그대로) 다음 정기 갱신이 같은 것을 보여 준다.

## 4-3. 배포 후 공개 확인 (`pages.yml`의 `verify` 잡, D-41)

배포 워크플로가 초록이어도 "새 글이 공개 주소에서 열린다"는 보장은 없다(빌드 산출물에서 글이 빠졌거나 공개 CDN이 이전 응답을 들고 있을 수 있다). `deploy` 잡 뒤의 `verify` 잡이 `scripts/verify_pages_deploy.py`로 다음을 확인한다(표준 라이브러리만 사용, 잡 제한 15분).

1. 저장소 `_posts`에서 **공개될 가장 새 글**(두 언어 모드면 같은 시각의 KR/EN 쌍, 국문 단독이면 그 글 하나)을 고른다. `published: false`(`False`·`no`·`off`·`null`·빈 값, 따옴표 친 값은 보수적으로 포함. 키를 따옴표로 감싸거나 콜론 앞에 공백을 둔 `"published": false`·`published : false`도 같은 키)와 미래 `date`(Jekyll 기본값 `future: false`)는 사이트에서 빠지므로 제외하고 그다음 새 글을 본다. 전부 제외되면 `건너뜀`(초록, 요약에 이유). `_posts` 폴더 자체가 없으면 설정 오류(종료 2) — 조용히 건너뛰면 검증이 꺼진다.
2. 그 글의 공개 주소를 `_config.yml`의 `permalink`(`:year :month :day :title`만 계산)와 파일명, 글 자신의 front matter(`permalink`·`slug`·`date`)로 **계산**해 HTTP 200으로 열리는지 본다. 계산할 수 없는 패턴이면 공개 `posts.json`의 `absoluteUrl`(같은 출처 https만)을 쓴다. 공개 `posts.json`은 보조 정보(소비자가 읽는 목록에 같은 주소로 실렸는지, 다르면 경고)이며 낡았다는 이유로는 실패시키지 않는다. 다만 계산한 주소가 안 열릴 때 `posts.json`이 알려 준 같은 출처 https 주소가 열리면 그 주소로 확인하고 경고만 남긴다(주소 계산이 Jekyll과 달랐을 때의 안전망).
3. 안 열리면 **마감 720초**까지 다시 확인한다. 대기는 **10초에서 2배씩 늘어난다**(10·20·40·80·160초, 이후 160초 — 기본값이면 시도는 0·10·30·70·150·310·470·630초 부근 8번). 다음 시도가 마감 뒤에 시작하게 되면 그만두고, 마감 뒤에는 새 시도도 새 요청도 시작하지 않는다(첫 시도는 마감과 무관하게 끝까지). **시도마다 요청 모양을 바꾼다**(아래). 요청 하나는 소켓 연산별 15초·전체 30초가 상한이고, 글 주소는 상태만 보므로 본문을 읽지 않는다. 끝내 안 열리면 종료 1(`::error::`)로 배포 실행이 빨강이 된다. 실행 요약에는 시도 기록(시도별 경과 초·요청 모양·상태)과 마지막 응답의 상태·`X-Cache`·`Age`·`Last-Modified`가 남아 '캐시에 남은 404'와 '진짜 미반영'을 가려 볼 수 있다. 진행은 로그에 시도마다 실시간으로 찍힌다.

**공개 CDN과 요청 모양**(2026-10-25 독립 검증 실측, 구현자 재확인): 공개 CDN(Fastly)은 200 응답을 `Cache-Control: max-age=600`으로 보관하고, 없는 주소의 **404도 보관**한다(404 응답에는 `Cache-Control`이 없다). 쿼리 문자열(`?cb=…`)·`Cache-Control: no-cache`·`Pragma` 요청 헤더로는 이 보관을 피하지 못한다. 그래서 첫 요청이 배포 전파 전이라 404를 받으면, 같은 주소를 같은 모양으로 다시 요청하는 재시도는 그 404를 계속 돌려받아 마감에 빨강이 된다(옛 설계 — 검증자의 모델로 재현, 이 PR의 `CdnRotationTest`가 같은 시나리오를 고정한다). 404 보관은 **최대 약 18분**이다(검증자 1회 측정: `Age` 963~1078초까지 HIT, 약 1114초에 MISS. 구현자가 같은 날 한 관측은 한 객체가 `Age` 497초까지 HIT였고 나머지는 136~266초에 새로 바뀌어 차이가 있다 — **보관 시간은 불확실**하다). 이 보관을 피하려고 시도마다 캐시 키가 달라지는 요청 모양을 바꾼다. 첫 시도는 정규 주소이고 이후 순서는 ① 끝에 `index.html` ② `Accept-Encoding: gzip` ③ `Accept-Encoding: deflate` ④ 첫 구간 뒤 `//`(`chanceblog//posts/…`) ⑤ 둘째 구간 뒤 `//`(`posts//2026/…`) ⑥ 끝에 `//` ⑦ 둘째 구간 뒤 `./`(`posts/./2026/…`) ⑧ `index.html`+gzip ⑨ `index.html`+deflate 이다(`SHAPES`). 검증자가 실제 사이트의 기존 글에서 모양마다 HTTP 200과 `X-Cache: MISS`(새 캐시 객체)를 확인했고, 구현자도 기존 글 한 건에 10가지 모양을 한 번씩 요청해 모두 200·MISS(`gzip` 응답은 `Content-Encoding: gzip`)임을, 없는 주소에는 10가지 모두 404·MISS(어떤 모양도 없는 글을 200으로 만들지 않음)임을, 같은 모양을 20여 초 뒤 다시 요청하면 404 `X-Cache: HIT`(`Age` 23~29초)임을 확인했다. `br`·`identity`·임의 토큰·대문자 호스트·`Accept-Language`·`Cookie`·퍼센트 인코딩은 같은 객체로 돌아와 쓰지 않는다. 성공은 상태 200으로만 판정한다. 이 주소에 쓸 수 없는 모양(슬래시로 끝나지 않는 주소의 `index.html` 등)은 건너뛰고 쓸 수 있는 모양만 돌린다. **한계**: 모양을 모두 쓴 뒤(기본값에서는 8번째 시도 다음이라 오지 않고 `--interval 1` 같은 작은 값에서만)에는 처음 모양으로 돌아가 보관 중인 404를 읽을 수 있다. 기본값의 마지막 시도는 약 630초이고 다음은 790초라 마감 720초 뒤라서, 그 뒤 약 90초는 보지 않는다. 첫 시도(정규 주소)가 404였다가 다른 모양으로 200을 확인하고 끝나면 정규 주소를 여는 독자는 CDN 보관이 끝날 때까지 404일 수 있어 요약에 경고로 남긴다. 첫 요청 전에 일부러 기다리는 시간은 두지 않았다(배포 직후 원본이 글을 내놓기까지의 지연을 실측하지 못해 추측으로 넣지 않음). 요약의 '해석'은 마지막 응답의 `Age`를 이 검사의 경과 시간과 견준다: `Age`가 경과 시간(+5초 여유) 이내면 이 검사가 앞서 보낸 요청이 남긴 404를 다시 읽은 것이고(그 요청 때 원본이 404를 줬다는 뜻), 더 크면 검사 시작 전부터 CDN이 들고 있던 응답, `MISS`이거나 `Age`가 없거나 0이면 원본이 직접 준 404(진짜 미반영 가능성)다. **배포 때 CDN이 비워지는지는 관측하지 못했다** — 병합 뒤 첫 배포의 요약에서 '시도 기록'과 `X-Cache`·`Age`·`Last-Modified`(새 글 주소와 배포 전부터 있던 `posts.json`)를 확인한다(`DEFECT_REGISTER.md` 하단 체크리스트).

**한계**: 이 확인은 가장 새 글(공개 가능한 것)의 공개 여부만 본다. 글을 추가하지 않은 커밋(이미지 교체·기존 글 수정·설정 변경)의 반영 실패는 이미 공개 중인 최신 글 때문에 통과한다. Jekyll 빌드 자체가 실패하는 경우(D-24형)는 `build` 잡이 먼저 빨강이 되고 `verify`는 건너뛰어지므로(skipped) 이 잡이 새로 잡는 것이 아니다. 또 워치독이 verify 실패를 빌드 실패 문구로 설명하고 취소된 실행을 다루지 못하는 문제는 워치독 쪽 작업이다(D-44). 글 선정·주소 계산의 알려진 차이: front matter는 블록 매핑의 한 줄 `키: 값`만 읽고(키 따옴표·콜론 앞 공백은 허용), 따옴표 친 `date: "… HH:MM:SS"`는 Jekyll이 사이트 시간대로 읽지만 이 스크립트는 UTC로 읽는다(사이트 시간대가 Asia/Seoul이면 미래 판정이 9시간 어긋난다. 이 저장소의 글에는 없다). 주소의 `:title`은 결합 문자(Mark) 등 일부 유니코드 범주를 Jekyll과 다르게 처리할 수 있다(N-5, 고치지 않음 — 한글·영문 slug에는 영향이 없다).

## 4-4. Chance 승인 흐름 — 초안 → 사람 승인 → 공개 (선택, 기본 꺼짐)

레지스트리 `chance.publish_flow`가 `pr`이면 Chance 엔진은 글을 직접 게시일 때와 똑같이 만들되(소스 선정·게이트·Gemini 폴백·슬롯 규칙 그대로 — 콘텐츠 출처가 `facts` 면 AI 없이 규칙으로 조립한 국문 단독 글이라 글 파일이 하나다. 아래 표·순서의 '글 둘'·'한국어·영어'는 두 언어 모드 기준이다) **main 에 바로 올리지 않고** 초안 브랜치(`ai/draft/…`)와 승인 PR 로 올린다. 운영자가 휴대폰 GitHub 앱에서 **PR 을 병합하면 그것이 공개**(사람의 push 가 `pages.yml`을 자동으로 실행시킨다)이고 **닫으면 폐기**다. 이유: 구글 게시자 정책은 수동 검토·큐레이션 없이 자동 생성된 콘텐츠에 광고를 두지 말라고 안내한다. 운영자가 2026-10-27 채팅으로 이 방향(채널 관리 계획의 D1 (a))을 승인했다.

**상태**: 코드와 시험은 있고 **기본값은 꺼짐(`direct`)이며 Chance 는 `pr` 로 켜져 있다.** `direct`는 이 기능을 넣기 전과 동작이 같다(레지스트리를 읽을 수 있는 한 — 읽지 못하면 아래 '스위치와 검증'처럼 멈춘다. 같은 가짜 입력으로 main 의 `generator.py`와 새 코드를 여러 시나리오에서 돌려 표준 출력·종료 코드·생성 파일·이력·실행 요약이 바이트 단위로 같음을 확인했다). `publish_flow`를 `pr`로 바꾸는 변경은 별도의 **T3**(게시 방식)이고 저장소 설정 하나가 먼저 필요하다([`ACTIONS_GUIDE.md`](./ACTIONS_GUIDE.md) 3-17). **실제 GitHub 에서는 한 번도 돌려 보지 않았다.** 시험은 임시 git 저장소(bare origin)와 가짜 GitHub 클라이언트로 한 것이라, PR 만들기·라벨·병합 뒤 배포는 켠 뒤 처음 관측해야 한다(3-17의 확인 목록, [`DEFECT_REGISTER.md`](./DEFECT_REGISTER.md) 하단 관측 체크리스트).

| | `direct`(기본, 옛 동작) | `pr`(승인 흐름 — 지금 Chance) |
|---|---|---|
| 글 만들기 | 소스 선정·게이트·Gemini 폴백·슬롯 규칙 | **같음** |
| 글이 가는 곳 | main 에 바로 커밋 | 초안 브랜치 `ai/draft/…`(글 파일뿐 — 둘, 국문 단독이면 하나)와 승인 PR. main 에는 이력 항목만 따로 커밋 |
| 공개 | 커밋 뒤 `gh workflow run pages.yml`(봇의 push 는 push 이벤트를 만들지 못한다) | 운영자가 PR 을 병합 = 사람의 push → `pages.yml` 자동 실행. 이 워크플로는 배포를 요청하지 않는다 |
| 폐기 | 해당 없음 | PR 을 닫는다. 같은 슬롯은 같은 날 다시 만들지 않고 브랜치는 7일 뒤 자동으로 지운다 |
| 실행 요약의 결과 | `PUBLISHED` | 만들기 `DRAFT_CREATED` → 올리기 단계 `DRAFT_OPENED`(실패 `DRAFT_BRANCH_ONLY`) |
| 연습 실행(`dry_run`) | 파일·커밋·게시 없음 | 같음(브랜치·PR 도 없음. 원격 브랜치 확인도 하지 않는다) |

**스위치와 검증**: 레지스트리 `chance` 항목의 `publish_flow`(`direct`|`pr`, 없으면 `direct`)다. 검증기(`python -m pipeline.registry`, REG-1)는 값이 둘 중 하나인지, `platform`이 `jekyll-git`인지(Blogger 의 사람 확인 단계는 `mode: draft`의 초안함이다), `pr`이면 `mode`가 `auto`인지(자동으로 만들고 사람이 승인) 본다. 값은 두 곳에서 같은 함수(`pipeline/drafts.py`의 `chance_flow`)로 읽는다: 워크플로의 `발행 흐름 확인 (레지스트리 publish_flow)` 단계(`python -m pipeline.draft_flow flow`, 표준 라이브러리만 써서 의존성 설치 전에 돈다 — 출력은 `steps.flow.outputs.flow`)와 `generator.py`. **읽지 못하거나 값이 틀리면 직접 게시로 떨어지지 않고 멈춘다**(단계가 빨강으로 끝나 글을 만들기 전에 종료). 승인 흐름을 켜 둔 채 레지스트리 오류 때문에 승인 없는 게시가 나가는 일을 막으려는 것이다. 같은 이유로 **직접 게시(`direct`)에서도 깨진 레지스트리면 글을 만들기 전에 멈춘다**(레지스트리는 CI 가 PR 마다 검증하므로 정상 운영에서는 달라지는 것이 없다). **켜는 변경(T3)은 두 줄이다**: `pipeline/blogs.json`의 `publish_flow`와, 그 값을 지금 값으로 못 박아 둔 표지판 시험의 기준 `tests/draft_helpers.py`의 `REAL_PUBLISH_FLOW` — 표지판 시험(`tests/test_drafts.py`·`tests/test_generator_drafts.py`의 실제 레지스트리 시험 4개, `tests/test_batch2_integration.py`의 `test_the_real_registry_is_unchanged_by_the_merge`, `tests/test_ops_inbox_drafts.py`의 `test_the_real_registry_gives_chance_blogger_and_package_rows_with_nothing_pending`)이 모두 이 한 상수를 읽는다. 레지스트리만 바뀌면 이 시험들이 빨강이 되고, 둘을 함께 바꾸면 전체 시험이 통과한다(`pr`로 바꾼 사본의 전체 시험으로 확인).

**실행 순서(`pr`)**: ① `발행 흐름 확인`이 `pr`을 읽고 실행 요약에 한 블록을 남긴다. ② `generator.py`가 평소처럼 `_posts/`에 글 둘을 쓰고 `history.json`에 항목을 더한다. 항목에 `flow: "pr"`·`branch`·`paths`(글 파일 둘의 저장소 상대 경로)가 더해지고 결과는 `DRAFT_CREATED`다. ③ `변경 사항 커밋`·`Pages 배포 실행` 단계는 건너뛴다(`steps.flow.outputs.flow != 'pr'`). ④ `초안 올리기와 승인 PR 열기 (승인 흐름일 때만)` 단계(`python -m pipeline.draft_flow deliver`)가 다음을 한다.

1. 글 둘만 담은 커밋을 새 초안 브랜치에 만들고, 기준 브랜치(main)로 돌아와 **이력 파일만 담은 커밋**을 만든다(커밋 작성자는 `github-actions[bot]`).
2. 초안 브랜치를 push 하고, 이어서 이력 커밋을 main 에 push 한다(거절되면 `pull --rebase` 뒤 최대 3번). 이력 push 가 끝내 실패하면 **방금 올린 초안 브랜치를 지우고(롤백)** 빨강(종료 1)으로 끝난다 — 이력 없는 초안이 남아 같은 슬롯을 또 만들지 않게, 다음 정기 실행이 그 슬롯을 처음부터 다시 만든다.
3. PR 을 연다(5xx·네트워크 오류는 2초·5초 간격으로 재시도, 이미 같은 브랜치의 PR 이 있으면 그 번호를 쓴다). 라벨 `초안`·`채널:Chance`를 붙인다(없으면 만든다). 실패해도 PR·종료 코드는 그대로지만 조용히 넘기지 않는다 — `::warning::`과 요약 줄을 남기고 모음 즉시 갱신 요청은 하지 않으며, 다음 실행의 정리가 라벨을 다시 붙인다(아래 '실패 안전'·'정리').
4. 남은 초안을 정리한다(아래 '정리').

직접 게시 단계와 이 단계는 서로 배타적이다(`if` 조건이 반대). 이 단계는 연습 실행이면 실행되지 않고, 프로그램 안에서도 `DRY_RUN`·`PIPELINE_PAUSE`가 켜져 있거나 `GITHUB_TOKEN`·`GITHUB_REPOSITORY`가 없으면(로컬 실행) 아무것도 쓰지 않는다.

**이력 항목만 main 에 따로 커밋하는 이유**(설계 결정과 대안): 이력 파일을 글과 같은 PR 에 두면 슬롯 중복 방지가 초안 브랜치의 존재에만 의존하고, 열린 PR 이 둘이 되면 `history.json`의 같은 줄을 둘 다 고쳐 하나를 병합한 뒤 다른 쪽이 충돌한다(휴대폰에서 풀 수 없다. 임시 저장소 시험으로 재현했다). 별도 원장 파일(`drafts.json`)을 두면 `history.json`과 이중 장부가 되고 소비자(워치독·현황판)가 읽을 파일이 하나 더 늘어난다. 그래서 이력 항목(필드 셋 추가)을 생성 시점에 main 에 커밋하고 PR 에는 글 파일 둘만 둔다: 슬롯·제목(0.6/0.7)·이미지·분야 중복 검사가 지금처럼 main 의 이력만 읽고, 초안이 몇 개 열려 있어도 PR 끼리 충돌하지 않는다. **대가**: 닫아서 폐기한 초안의 이력 항목도 남아 그 슬롯·주제·이미지는 다시 쓰지 않는다(의도한 동작이지만 '이력에 있는 글 = 공개된 글'이 더는 아니다). 이력으로 글 수를 세는 곳(예: 확인 필요 모음의 '최근 24시간 글 수' 현황)은 초안도 센다 — 공개 여부는 글 파일이 main 에 있는지로 판단한다.

**슬롯 상태와 결과 코드**(`generator.py`의 `slot_state`가 이력으로 판정한 것을 `pipeline/drafts.py`의 `refine_slot_state`가 다듬는다):

| 그 슬롯의 상태 | 판정 | `[SKIP] code=` (종료) |
|---|---|---|
| 이력 항목 없음, 초안 브랜치도 원격에 없음 | 만든다 | (없음) |
| 이력 항목이 `flow: "pr"`이고 `paths`의 글이 main 에 있음(병합됨) | 이미 공개됨 | `ALREADY_PUBLISHED` (0) |
| 이력 항목이 `flow: "pr"`이고 글이 main 에 없음(승인 대기이거나 닫혀 폐기됨) | 같은 슬롯을 다시 만들지 않음 | `DRAFT_PENDING` (0, 정상 건너뜀) |
| 이력 항목은 없는데 그 슬롯의 초안 브랜치(`ai/draft/<날짜>-s<슬롯>`)가 원격에 있음(이력 쓰기가 실패한 드문 경우) | 같은 슬롯을 다시 만들지 않음 | `DRAFT_PENDING` (0) |
| 원격 브랜치를 확인하지 못함(`git ls-remote` 실패) | 이번 실행만 건너뜀, 다음 실행이 다시 본다 | `DRAFT_CHECK_FAILED` (0, `::warning::` 고정 문장) |

수동 실행에는 슬롯이 없다(`slot=None`): 브랜치 이름은 `ai/draft/<날짜>-m<HHMMSS>`(KST 생성 시각)이고 슬롯 판정은 하지 않는다(수동 실행은 원래 하루 상한·슬롯 규칙과 무관하다 — 제한 재개 잠금이 켜지면 상한은 센다, §4-9). 슬롯 둘(9시·18시)은 서로 다른 브랜치·이력 항목이라 간섭하지 않는다.

**승인 PR 의 모양**(운영자가 읽고, 현황판·워치독이 알아보는 값):

| 항목 | 값 |
|---|---|
| 작성자 | `github-actions[bot]`(`GITHUB_TOKEN`) |
| head → base | `ai/draft/<YYYY-MM-DD>-s<슬롯>`(정기) 또는 `ai/draft/<YYYY-MM-DD>-m<HHMMSS>`(수동) → `main` |
| 제목 | `[초안][Chance] <한국어 제목> / <영어 제목>`(국문 단독이면 `[초안][Chance] <한국어 제목>`) — 제목마다 80자, 전체 200자 이하, 소독됨 |
| 라벨 | `초안`(색 `c2e0c6`)·`채널:Chance`(색 `bfdadc`) — 이름·색·설명은 `pipeline/draft_labels.py` 한 곳의 표를 모든 초안 라벨 코드가 읽는다(R2-5). 없으면 만든다. 이미 있는 라벨은 바뀌지 않는다(이름만 보고 색·설명을 건드리지 않는다) — 그래서 이 표의 값은 새로 만드는 라벨에만 쓰이고, 라벨 색·설명은 세 경로(이 PR·티스토리·네이버 이슈·확인 필요 모음)에서 정의상 달라진 유일한 출력이다(R2 수정 P6) |
| 바뀐 파일 | `_posts/…` 하나(국문 단독 — 두 언어 모드면 한국어·영어 두 개)뿐. `history.json`은 PR 에 없다 |
| 본문 | 승인 안내(운영자 @멘션) · 요약(분야·출처·원문 링크·발행 슬롯) · 제목 · 첫 문단 발췌 · 자동 점검 결과(분량·원문 인용·출처 목록·고지문·제목 유사도) · 승인 체크리스트 · 안내. 9,000자 이하 |
| 체크리스트 | 정확히 `- [ ] 원문과 수치·사실을 대조했다` / `- [ ] 제목·요약에 문제가 없다` / `- [ ] 병합 = 공개(사람 검토 단계)` 세 줄 |
| 검사(CI) | **돌지 않는다**: `GITHUB_TOKEN`으로 연 PR 은 `pull_request` 워크플로를 시작시키지 않는다(GitHub 규칙, 켠 뒤 관측). 글 파일만 바뀌어 병합에 필요하지 않다. 라벨 `초안`이 붙은 PR 은 확인 필요 모음이 '초안 대기'(지금 해야 할 일) 한 줄로 보여 준다([`OPS_INBOX.md`](./OPS_INBOX.md) §3 의 `초안(PR)` 행) |

이력 항목(`history.json`)은 Chance 의 기존 필드(`date`·`topic`·`kr_title`·`en_title`·`kr_image`·`en_image`·`slot`·`lane`·`source`·`source_url`)에 `flow`(`"pr"`)·`branch`·`paths`가 더해진 것이다. 별도 원장 파일은 없다.

**PR 본문 소독**: PR 제목·본문에는 (콘텐츠 출처가 `feed` 면) AI 가 쓴 글과 외부 피드 문구가, (`facts` 면 — 지금 값) 규칙으로 조립한 글이 들어간다. 모두 `pipeline/drafts.py`의 `neutralize()`를 거친다 — 보이지 않는 글자·방향 제어 문자 제거, HTML 주석과 `script`·`style` 류 블록 제거, 비밀 모양 가리기(`mask`), 한 줄로 접기(`::`·`##[` 포함), `<`·`>`·`[`·`]`은 전각으로, 백틱은 작은따옴표로, `~`는 전각으로, 문자 참조(`&#64;` 등)는 `&amp;`로 감싸고, `@`·`#`·`://`·`www.` 뒤에는 폭 없는 공백을 넣어(멘션·이슈 참조·자동 링크 무력화) 길이를 제한한다. 운영자 멘션과 원문 링크(안전한 단순 https 주소만)는 이 모듈이 직접 붙인다. 토큰은 환경변수로만 받고 로그·오류·요약에 쓰지 않으며, `::error::`·`::warning::` 줄에는 외부 문자열이 없는 고정 문장만 쓴다. REST 호출은 표준 라이브러리(`urllib`)만 쓴다.

**실패 안전**(만든 글을 잃지 않는다):

| 상황 | 결과 | 종료 | 사람이 할 일 |
|---|---|---|---|
| PR 열기가 거부됨(403 — 저장소 설정 'Allow GitHub Actions to create and approve pull requests'가 꺼져 있는 경우 등)·API 오류·재시도 뒤에도 5xx | 초안 브랜치와 이력은 그대로. 요약 `DRAFT_BRANCH_ONLY` + 안내(설정을 켜거나 GitHub 화면에서 직접 PR 열기). 슬롯은 처리된 것으로 취급해 다시 만들지 않는다. 다음 정기 실행의 정리가 최대 3일 동안 PR 열기를 다시 시도한다(경고만) | **1(빨강)**, Actions 실패 알림이 간다 | 설정을 켜면 다음 실행(30분 안)이 PR 을 다시 연다. 급하면 브랜치 화면의 'Compare & pull request' |
| 초안 브랜치 push 실패 | 이력이 아직 없으므로 슬롯은 처리되지 않았고 다음 정기 실행이 처음부터 다시 만든다 | 1 | 로그 확인 |
| 이력 push 가 3번 모두 거절됨 | 방금 올린 브랜치를 지운다(롤백) | 1 | 다음 실행을 기다린다 |
| 라벨 붙이기 실패(R2 수정 P1) | PR 은 열렸고 발행에는 영향 없음. 하지만 모음은 라벨 `초안`으로만 초안 PR 을 알아보므로 라벨이 없으면 `📝 발행 대기`와 '초안 대기'가 나오지 않는다. 그래서 사유 한 줄에 이어 `::warning::` 고정 문장을 남기고, 실행 요약에 '라벨을 붙이지 못해 발행 대기 알림이 가지 않을 수 있습니다' 줄을 쓰며, **모음을 바로 갱신하도록 요청하지 않는다**(요청해도 나타나지 않고 성공 문구만 거짓이 된다). 다음 실행의 정리 단계가 열린 초안 PR 중 우리 라벨(`초안`·`채널:…`·`폐기`)이 하나도 없는 것에 라벨을 다시 붙이고(실패하면 경고·실패 수에 세고 그다음 실행이 다시 시도), 붙으면 그때 모음을 부른다 | 0 | 급하면 PR 화면에서 라벨 `초안`·`채널:Chance`를 직접 붙인다. 쓰지 않을 초안은 라벨을 떼지 말고 `폐기`를 붙이거나 PR 을 닫는다 — 라벨을 모두 떼면 다음 정리가 다시 붙이고, `초안`만 뗀 PR(`채널:…`·`폐기`가 남은 것)은 일부러 한 일로 보아 건드리지 않는다 |
| 정리 실패·정리 중 예상 밖 오류 | PR 은 열렸고 발행에는 영향 없음. 로그와 요약에 사유, `::warning::` 고정 문장 | 0 | 다음 실행이 다시 시도 |
| 확인 필요 모음 즉시 갱신 요청 실패(권한·설정·네트워크, R2-4) | PR 은 열렸고 발행에는 영향 없음. 로그에 사유 한 줄과 `::warning::` 고정 문장, 요약에 '요청하지 못했습니다' | 0 | 다음 정기 갱신(보통 3–6시간)이 '초안 대기'를 보여 준다. 급하면 `[공통] 확인 필요 모음`을 수동 실행. 계속 실패하면 `ops-inbox.yml` 에 수동 실행 트리거가 있는지·`chanceblog.yml` 에 `actions: write` 권한이 있는지 본다 |

**정리**(`deliver` 단계 끝, 열린 PR 목록은 저장소 안의 `ai/draft/` 브랜치에서 연 것만): PR 이 없는 초안 브랜치는 만든 지 3일 안이면 PR 을 다시 연다(글은 원격 브랜치에서 읽는다). 병합됐거나 닫힌 브랜치, 그리고 PR 이 없는 오래된 브랜치는 이름의 날짜로 7일이 지나면 지운다. **열린 PR 이 있는 브랜치는 오래돼도 지우지 않는다.** 열린 PR 인데 우리 라벨(`초안`·`채널:…`·`폐기`)이 하나도 없으면 라벨을 다시 붙이고 붙으면 확인 필요 모음을 바로 부른다(R2 수정 P1 — 라벨 붙이기가 한 번 실패한 PR 이 영영 무라벨로 남지 않게. 한 번의 호출로 둘을 함께 붙이므로 '하나도 없음'이 실패의 모양이다. PR 목록이 라벨을 알려 주지 않았거나 운영자가 일부러 `초안`만 뗀 PR 은 건드리지 않고, 라벨이 있는 PR 에는 호출이 없다). `ai/draft/` 아래라도 이름 형식(`<날짜>-s<슬롯>`·`<날짜>-m<HHMMSS>`)이 아니면 건드리지 않는다. PR 목록은 저장소의 최근 PR 300건까지만 읽으므로, 끝까지 읽지 못했으면 '목록에 PR 이 안 보이는' 브랜치는 PR 이 없다는 증거가 아니라서 지우지 않는다(닫힌 PR 이 보이는 브랜치는 지운다). 정리 실패는 경고일 뿐 발행을 실패시키지 않는다. 정리는 이 단계에서만 돌므로 `direct`로 되돌린 뒤 남은 `ai/draft/…` 브랜치는 직접 지운다.

**워치독**: 승인 흐름에서는 새 글이 안 나온 것이 멈춤이 아니라 승인 대기일 수 있다. `pipeline/health.py`는 `publish_flow: pr` 블로그에 열린 초안 PR 이 있으면 `STALE`·`NO_POSTS_DAY`를 `DRAFT_WAITING`(경고, 대기 N건·가장 오래된 N일)으로 바꾼다(§4-2). 열린 초안이 없거나 목록을 읽지 못했으면 예전처럼 `STALE`이 울린다 — 초안을 닫기만 하고 새 글이 안 나오는 것은 정말 멈춘 것이다. 열린 초안이 있어도 3일 이상 방치됐는데 새 초안·병합이 `max_gap_hours` 넘게 없으면 `STALE`을 경고로 함께 남긴다(§4-2의 `DRAFT_WAITING` 행). 이 규칙이 맞게 돌도록 워치독의 두 판정을 바꿨다(직접 게시에서는 결과가 같다): ① 글이 올라온 시각은 초안을 만든 시각이 아니라 **병합 시각**이다 — 글 파일을 더한 커밋을 `git log --first-parent`로 찾는다(기본 이력 단순화는 병합 대신 초안 브랜치의 커밋을 보여 줘 늦게 병합하면 `STALE`이 헛울리고 `PAGES_NOT_DEPLOYED`의 기준 시각이 어긋난다). ② 병합하지 않은 초안의 이력 항목(`flow: "pr"`)은 글 커밋 날짜를 알 때 '글이 나온 날'로 세지 않는다(`NO_POSTS_DAY`가 가려지지 않게. 얕은 복제라 날짜를 모르면 예전처럼 이력으로 판단).

**사이트 반영 확인**: PR 병합은 main 에 push 이벤트를 만들어 `pages.yml`이 자동으로 돌고 `verify` 잡(§4-3)이 가장 새 글 쌍의 공개 주소를 확인한다. 글에는 front matter `date`가 없어 Jekyll 은 파일 이름의 날짜(만든 날) 자정을 글 날짜로 쓰는데, 이는 병합 시점에 과거이거나 같은 날이라 `future: false`에 걸리지 않는다. 대신 늦게 병합한 글은 공개된 시각이 아니라 만든 날짜 자리에 놓인다(사이트 목록·피드의 순서와 날짜 표시가 병합일이 아니라 만든 날을 따른다). 알려진 한계: `verify`는 가장 새 글 쌍만 보므로 **오래된 초안을 더 새 글보다 늦게 병합하면 그 글은 따로 확인되지 않는다**(새 글이 이미 열려 있으면 통과). 병합 방식(Merge commit·Squash·Rebase)은 글 파일이 main 에 생기기만 하면 되므로 무엇이든 슬롯 판정에 영향이 없고, 워치독은 어느 방식이든 main 줄기에서 글 파일을 더한 커밋의 시각을 글이 올라온 시각으로 본다(위 '워치독' ①).

**알려진 한계와 미관측**: ① PR 만들기·라벨 붙이기·병합 뒤 배포가 실제 GitHub 에서 의도대로 도는지는 켠 뒤 처음 관측한다. ② 저장소 설정 'Allow GitHub Actions to create and approve pull requests'는 [`ACTIONS_GUIDE.md`](./ACTIONS_GUIDE.md) 5-1에 켜짐(이슈 수정이 PR 을 만든 것이 근거)으로 기록돼 있으나 이 변경을 만든 쪽에서 화면을 확인하지 못했다. ③ 초안을 만든 실행이 도중에 죽으면 두 가지가 남을 수 있다. 이력 push 뒤 PR 열기 전이면 PR 없는 브랜치가 남고 정리가 3일 동안 PR 을 다시 열어 본다. 초안 브랜치 push 뒤 이력 push 전이면 이력 항목이 없는 브랜치가 남는다: 그 슬롯은 `DRAFT_PENDING`(원격 브랜치 확인)이라 다시 만들지 않지만 PR 은 열리지 않고 브랜치는 7일 뒤 지워진다 — 로그의 '이력 항목이 없어 다시 열지 못합니다' 줄이 단서이고, 급하면 브랜치에서 직접 PR 을 연다. ④ 이력 항목은 초안을 만들 때 main 에 들어가고 글은 병합 때 들어오므로, 병합 전에는 이력에 있는 글이 사이트에 없다. 이력을 읽는 곳(중복 검사·확인 필요 모음의 현황)은 이를 구분하지 못한다(위 '대가'). ⑤ 봇 PR 에는 검사가 돌지 않아 병합 전에 사람이 글을 읽는 것이 유일한 검증이다(그래서 이 흐름이 있다). ⑥ main 에 '상태 검사 필수'나 'PR 필수' 보호 규칙을 켜면 봇이 연 초안 PR 은 검사가 없어 병합이 막히고 봇의 이력 push 도 거부된다([`ACTIONS_GUIDE.md`](./ACTIONS_GUIDE.md) 5장 경고와 같다). ⑦ 라벨을 붙이는 호출이 `pull-requests: write`만으로 되는지(`issues: write`가 필요한지)는 켠 뒤 관측한다 — 안 되면 라벨 없이 PR 만 열리고 `::warning::`과 요약 줄이 남는다. 이때 정리 단계의 다시 붙이기도 같은 호출이라 같은 이유로 계속 실패하므로 모음이 그 PR 을 알아보지 못해 `발행 대기` 알림이 가지 않는다 — 켠 뒤 첫 관측에서 PR 에 라벨 두 개가 붙었는지 반드시 본다. 제목 접두 `[초안][Chance]`와 브랜치 이름은 사람이 알아보는 단서일 뿐 모음의 판단 기준이 아니다(워치독은 브랜치 이름으로 열린 초안 PR 을 센다).

## 4-5. 텔레그램 알림 계층 (`pipeline/notify.py`, 2026-10-27)

새 글 발행·초안 발행 대기·확인 필요를 **휴대폰 텔레그램**으로 알리는 보조 계층이다(운영자 요청). 표준 라이브러리만 쓰고(`urllib`, Python 3.10 호환 — Chance 워크플로는 `google-genai` 외에 설치하는 것이 없다), 시크릿 `TELEGRAM_BOT_TOKEN`·`TELEGRAM_CHAT_ID`가 **둘 다** 있을 때만 켜진다. 하나라도 없으면 아무것도 보내지 않고, 호출하는 쪽의 출력도 예전과 바이트 단위로 같다(알림 단계 명령만 `텔레그램 알림: 건너뜀(시크릿 없음)` 한 줄을 남긴다). 운영자용 설정: `.github/editorial/TELEGRAM_SETUP.md`.

| 이벤트 | 함수(`Notifier`의 메서드이자 같은 이름의 모듈 함수) | 호출 자리 | 내용 |
|--------|------|------|------|
| 새 글 발행 | `notify_chance_published(posts, run_info)` | `chanceblog.yml`의 마지막 단계 `텔레그램 알림(새 글)` → `python -m pipeline.notify chance-published --commit HEAD` | 방금 push 한 커밋이 **새로 더한** `_posts/**.md`(부모가 있는 커밋만, `published: false` 제외)를 (날짜·시각)으로 짝지어 한·영 한 쌍(국문 단독이면 글 하나)을 한 통으로: 제목 둘(글마다 하나)·분야·출처·예상 공개 주소 둘(글마다 하나)(`scripts/verify_pages_deploy.py`의 주소 계산을 그대로 씀)·배포 안내("배포가 끝나기까지 약 3분 — 일찍 열면 404 가 최대 약 18분 보관될 수 있으니 3분 뒤에 열어 보세요", D-41)·실행 기록 링크, 버튼 `한글 글`·`English`(있는 글만) |
| 발행 대기 | `notify_draft_waiting(channel_label, title, where, url=None)` | `notify_blogger_result`가 `draft_uploaded`에서 부른다. **Chance 승인 대기와 티스토리·네이버 초안 패키지는 확인 필요 모음 점검(`scripts/ops_inbox.py`)이 이 함수를 한 건씩 부른다(R2-4, §4-2-1; 초안 패키지는 2026-12-30)** — PR 초안은 PR 번호·병합하면 공개, 이슈 초안(패키지)은 GitHub 이슈 번호·본문을 복사해 직접 발행 | `📝 발행 대기 — 채널: 제목 → 어디서 무엇을 하면 되는지` + 허용된 주소면 `열기` 버튼 |
| Blogger 결과 | `notify_blogger_result(result_code, title, url, blog_label, extra_prefixes)` | `pipeline/run.py`가 게시·초안 업로드에 성공했을 때(`posted`·`draft_uploaded`), 이력·초안 파일·실행 요약을 모두 쓴 **맨 마지막에**(알림이 느리거나 그 사이 실행이 끊겨도 올라간 글의 기록이 먼저 남는다) | `draft_uploaded` → 발행 대기 문구(Blogger 대시보드 → 초안에서 확인·게시), `posted` → `✅ 게시됨`(글 주소가 레지스트리의 블로그 주소 아래일 때만 `글 보기` 버튼). 실패·저장소 파일만 저장·연습 실행은 보내지 않는다(실패는 확인 필요 모음·Actions 실패 알림이 맡는다) |
| 확인 필요 | `notify_ops_alert(item_lines, inbox_url, count)` | `scripts/ops_inbox.py`가 코멘트(@멘션)를 쓰려고 할 때(연습 제외) — 같은 `new_items`, `inbox.alert_lines()`가 코멘트와 같은 제목 줄을 만든다 | **평문** 한 통(`📌 확인 필요 모음 — 새로 해야 할 일 N건` + 항목 제목 줄 최대 10줄), 버튼 `확인 필요 모음 열기`. 새 항목 중 **초안 대기**(`draft:<번호>:wait`, PR·이슈)는 이 통에서 빼고 위 `발행 대기`로 따로 간다(R2-4; 이슈 초안은 2026-12-30) |
| main 검사 실패 | `notify_main_check_failed(sha, actor, run_url)` | `guardrails.yml`(`[공통] 저장소 규칙·테스트 자동 검사`)의 **`alert` 잡** → `python -m pipeline.notify main-check-failed` (2026-11-02, 이슈 #90). `push` 중 `github.ref` 가 `refs/heads/main` 인 것(main 에 올라간 변경 — 직접 push·PR 병합)에서 `validate` 가 실패했을 때만 한 번(3.10·3.12 두 칸이 모두 떨어져도 한 통), 병합 전 브랜치 push 의 사전 검사 실패는 보내지 않는다 — PR 은 이 검사로 돌지 않으므로 'PR 검사 실패'가 따로 없고, AI 브랜치(`ai/claude/**`) push 의 사전 검사 실패도 보내지 않는다(AI 가 먼저 고치는 일이다. 이 잡은 push 한 커밋의 코드가 텔레그램 시크릿과 함께 도는 잡이라 main 에서만 돌게 조건에 `github.ref` 를 건다 — `tests/test_notify_main_check.py` 가 조건 전체와 AI 브랜치·PR·수동에서 안 도는 것을 고정한다). 값(커밋·올린 사람·실행 주소)은 명령 줄이 아니라 Actions 환경변수(`GITHUB_SHA`·`GITHUB_ACTOR`·`GITHUB_REPOSITORY`·`GITHUB_RUN_ID`)에서만 읽고 모양을 확인한 것만 글에 넣는다. 알림 단계는 `continue-on-error`·`timeout-minutes: 2`이고 보내지 못해도 종료 코드 0. **2026-12-30 운영자 요청으로 기본 꺼짐** — 독립 스위치 `TELEGRAM_MAIN_CHECK_ALERT` 가 켜짐 값(1·true·yes·on)일 때만 보내고, 값이 없으면 `텔레그램 알림: 건너뜀(설정 꺼짐 — main 검사 실패 알림)` 한 줄만 남긴다(지금 워크플로는 이 스위치를 넘기지 않아 꺼진 채로 돈다 — 켜려면 워크플로 `env` 에 더하는 T3 변경). `tests/test_notify_main_check.py` 의 DefaultOffSwitchTest 가 기본 꺼짐과 스위치를 고정한다 | **평문** 한 통 `🚨 main 검사 실패 — 방금 main 에 올라간 변경(커밋 7자리, 올린 사람)이 저장소 규칙·시험을 통과하지 못했습니다. Blogger·네이버 발행이 멈췄을 수 있습니다 …`, 버튼 `실행 열기`·`AI 에게 요청하기`(요청 양식). **한계**: 알림 명령은 `pipeline/{__init__,notify,llm,console,secret_patterns}.py` 다섯 파일만 가져다 쓰므로 이 파일들을 망가뜨린 변경은 이 알림도 못 보낸다(그 경우 확인 필요 모음이 2~6시간 뒤 알린다. `pipeline/run.py` 처럼 이 다섯 밖의 파일은 영향이 없다). 검사가 취소·시간 초과로 끝났거나 `guardrails.yml` 자체가 잘못돼 잡이 하나도 안 도는 경우, 같은 시각의 수동 실행이 push 실행을 취소한 경우에도 알림이 없다. 검사가 우연히 한 번 떨어져도(네트워크 등) 알림이 갈 수 있다 |
| 연결 확인 | `notify_test()` | `python -m pipeline.notify test`(`[공통] 텔레그램 알림 시험`) | `✅ 알림 연결 확인` |

**경로별 알림 — Chance 직접 게시와 승인 흐름(R2-6, 2026-11-09)**: 직접 게시에서는 글이 main 에 올라가는 순간 도는 알림이 승인 흐름에서는 초안 단계에서 돌지 않아서, 어느 알림이 어느 경로에서 가고 안 가는지 한곳에 적는다.

| 알림 | 직접 게시(`direct`) | 승인 흐름(`pr`) | 보내는 곳 |
|---|---|---|---|
| 새 글이 발행됐습니다(한·영 한 쌍·주소 버튼) | **간다** — 글을 main 에 push 한 실행의 마지막 단계(국문 단독이면 글 하나) | **안 간다** — 글을 main 에 커밋하지 않아 `steps.commit.outputs.pushed` 가 비고 단계가 돌지 않는다. 병합하면 push 이벤트로 사이트가 배포되지만 병합·공개를 알리는 알림은 없다(운영자가 직접 병합하므로 알려진 빈틈) | `chanceblog.yml` 의 `텔레그램 알림(새 글)` |
| 발행 대기(`📝`, PR 번호·병합하면 공개) | 해당 없음 | **간다**(R2-4) — 초안 PR 을 연 직후 모음을 바로 돌리고 그 점검이 한 건씩. PR 에 라벨이 붙은 때만(라벨 붙이기가 실패하면 다음 정리가 라벨을 다시 붙일 때까지 안 간다) | `ops_inbox.py`(`notify_draft_waiting`) |
| 확인 필요 모음의 새 해야 할 일(코멘트 @멘션 + `📌`) | 간다(실패한 실행·병합 대기 PR 등) | 간다 — 초안 PR 의 `초안 대기`는 코멘트로, 텔레그램은 `📝 발행 대기`로(같은 초안을 두 번 알리지 않는다) | `ops-inbox.yml` |
| 워치독 이슈 | 간다(`STALE`·`NO_POSTS_DAY`·`PAGES_NOT_DEPLOYED` 등) | 간다 — 단 열린 초안 PR 이 있으면 `STALE`·`NO_POSTS_DAY` 가 `DRAFT_WAITING`(경고)으로 바뀌고, 초안이 3일 이상 방치되고 새 초안·병합이 허용 시간 넘게 없으면 `STALE`(경고)이 함께 남는다(R2-2) | `watchdog.yml` |
| 실패 알림 | 글 작성 실행이 실패하면 Actions 실패 메일, 다음 모음 점검의 `해야 할 일` | 초안 PR 을 열지 못하면(`DRAFT_BRANCH_ONLY`) 실행이 빨강이라 같은 알림이 간다. 모음 즉시 갱신 요청이 실패하면 경고 주석만 남고 다음 정기 갱신이 보여 준다 | GitHub·`ops-inbox.yml` |
| 사이트 배포·반영 확인 | 새 글을 올린 실행이 배포를 요청한다 | 운영자가 PR 을 병합하는 push 가 배포를 실행한다(`pages.yml`의 `verify` 잡이 공개 주소를 확인) | `pages.yml` |

남은 빈틈: ① 승인 흐름에서는 병합 뒤 '새 글 공개' 텔레그램이 없다 ② 티스토리·네이버 초안 패키지의 `발행 대기`는 예약된 확인 필요 모음 점검(최대 약 2시간, GitHub 가 늦추면 더)에 기대고 생성 직후 즉시 알림·즉시 갱신 요청은 없다 ③ `발행 대기`는 확인 필요 모음의 점검에 기대므로 점검이 실패하면 정기 갱신(보통 3–6시간)까지 늦는다 ④ 즉시 갱신 요청(`workflow_dispatch`)이 실제 GitHub 에서 도는지는 켠 뒤 처음 관측한다 ⑤ 라벨 붙이기가 실패한 초안 PR 은 다음 실행의 정리가 라벨을 다시 붙일 때까지(정기 실행 간격, GitHub 예약이 늦으면 더) 모음이 알아보지 못해 `발행 대기` 알림이 가지 않는다 — 실패는 경고와 요약 줄로 드러나고, 라벨을 붙이는 권한 자체가 모자라면 정리 단계의 재시도도 실패해 알림이 계속 가지 않으므로 켠 뒤 첫 관측에서 PR 의 라벨을 본다(R2 수정 P1).

**실패 격리**: ① 모든 공개 함수는 예외를 던지지 않고 `Result(ok, sent, status, reason, detail)`를 돌려준다(분류 코드: `sent`·`disabled`·`not_applicable`·`invalid_token`·`invalid_chat_id`·`unauthorized`(401)·`chat_not_found`(400)·`forbidden`(403)·`not_found`(404)·`rate_limited`(429)·`server_error`(5xx)·`network`·`timeout`·`bad_request`·`parse_error`·`button_error`·`bad_response`·`limit`·`internal_error`). 호출하는 쪽도 한 번 더 감싼다 — Blogger 러너는 알림이 실패하거나 예외를 던져도 게시 결과·이력·요약·종료 코드를 바꾸지 않고(로그에 `[참고]` 한 줄과 고정 문장 `::warning::`만), 점검 모음은 코멘트·표식·종료 코드를 바꾸지 않는다(코멘트가 실패해 다음 점검이 같은 항목을 다시 알릴 때는 휴대폰 알림도 한 번 더 간다 — "놓치는 것보다 한 번 더 알리는 쪽이 낫다"는 기존 원칙, `docs/OPS_INBOX.md` §4). ② Chance 알림 단계는 `if: steps.commit.outputs.pushed == 'true'`(연습 실행은 push 가 없어 안 돈다)·`continue-on-error: true`·`timeout-minutes: 2`이고, 명령은 전송이 실패해도 종료 코드 0으로 끝나며 `::warning::`으로 드러낸다 — 확인 필요 모음이 "실행은 성공했지만 경고가 있습니다"로 모은다. `continue-on-error`는 이 단계 모양(run 이 `python -m pipeline.notify …` 한 줄 + `timeout-minutes`)에만 검증기 WF-6 이 경고하지 않는다. ③ 알림 시험(`test`)만 실패 때 종료 1(빨강)이다.

**전송 규칙**: JSON `POST https://api.telegram.org/bot<토큰>/sendMessage`, 제한 시간 15초, 링크 미리보기 끔. 본문 3,800자(UTF-16 코드 단위로 센다 — 이모지는 2, 텔레그램 한도는 4,096) 안으로 줄이고(잘리면 `…`), HTML 알림이 너무 길면 서식을 버리고 평문으로 보낸다. 한 실행(프로세스)에서 5통까지, 통 사이 1.1초(같은 채팅에는 초당 1통이 안전). 일시 오류는 다시 보낸다(L7, D-362): 429 는 `retry_after`(최대 10초)만큼, 연결 단계에서 확실히 안 간 네트워크 오류는 2 → 4 → 8초 간격으로 한 통에 최대 3번까지, 텔레그램이 받았을 수 있는 실패(요청을 다 보낸 뒤 응답이 끊김·5xx)는 한 번만 다시 보낸다. 통마다 첫 재시도 한 번은 한 실행 상한과 별개로 보장하고, 상한(`extra_retries_for` — 5통은 추가 4번·8통은 0번)은 그 위의 추가 재시도에만 써서 막힌 텔레그램에서도 한도 8통까지(1–8통)는 최악 시간이 270초(`RUN_TIME_BUDGET`) 안에 든다. HTML 해석 오류(400)는 서식 없이 한 번, 버튼 거부(400)는 버튼 없이 한 번 더 보낸다(한 통에 요청은 최대 6번). 400·401·403·404 는 다시 시도하지 않는다. 텔레그램 전송에는 멱등성 키가 없어 타임아웃 뒤 재시도로 같은 알림이 드물게 두 번 갈 수 있다(알림은 최소 한 번 가는 쪽을 택했다 — 받았을 수 있는 실패를 한 번만 다시 보내 같은 알림이 두 번 가는 일을 예전보다 늘리지 않았다).

**토큰 취급**(G-C12): 시크릿은 단계 `env`로만 넘기고(검증기 WF-13), 코드는 환경변수에서만 읽는다. 토큰이 요청 주소의 경로에 들어가므로 **예외 문구를 어디에도 쓰지 않고** 클래스 이름·HTTP 상태·텔레그램이 준 짧은 설명만 남기며, 돌려주는 모든 글에서 토큰·채팅 ID(와 URL 인코딩 형태·토큰 절반)를 지운 뒤 비밀 모양 패턴(`Telegram 봇 토큰`)으로 한 번 더 가린다. 외부·AI 유래 글(제목·출처 이름·항목 제목)은 비밀 모양 가리기 → 보이지 않는 문자·제어 문자 제거 → 한 줄로 접기 → 길이 제한 → HTML 이스케이프 순으로 소독하고(수백만 자짜리 입력에 정규식을 통째로 돌리지 않게 보이는 길이의 10배(최소 2,000자)까지만 읽는다), 주소는 허용 목록(`https://shine88pc.github.io/…`·`https://github.com/shine88pc/chanceblog/…`·`https://www.blogger.com/…`, 그리고 코드가 직접 주는 레지스트리의 블로그 주소)만 링크·버튼으로 건다(허용 밖 주소와, 제목·출처 같은 외부 글 속의 `https://…`·`tg://…` 는 `://`를 전각 콜론으로 바꿔 글자로만 둔다 — 텔레그램이 글자 그대로를 링크로 바꾸지 못하게).

**한계와 후속**(독립 검증 1차 반영): ① 새 글 알림은 사이트 배포를 요청한 직후에 오고 주소·버튼이 같이 간다. 배포가 퍼지기 전에 열면 공개 CDN 이 그 404 를 최대 약 18분 보관해(D-41) 독자에게도 한동안 404 가 보일 수 있어, 알림 문구와 안내서에 "3분 뒤에 열어 보세요"를 적었다. **후속 후보(코드는 아직 하지 않음)**: 알림을 `pages.yml`의 `verify` 잡(사이트 반영 확인) 성공 뒤로 옮기거나, 반영이 확인된 뒤에만 주소를 다는 것. ② 알림 단계의 조건은 `if: steps.commit.outputs.pushed == 'true'`뿐이라 암묵적으로 `success()`도 따른다 — 바로 앞 `Pages 배포 실행` 단계가 실패하면 알림도 건너뛴다(그때는 Actions 실패 알림 메일이 대신한다). ③ **WF-13 은 시크릿 이름이 글자로 나오는 곳만 본다**: `toJSON(secrets)`·`secrets[format(…)]`·`secrets: inherit` 처럼 이름 없이 넘기는 길과 외부 `uses:` 단계의 env 는 못 잡는다(기존 규칙도 못 잡던 것). **작업 D 처리(2026-10-27, `blogger.yml`의 재사용 워크플로화)**: 부르는 쪽(`blogger-en.yml`·`blogger-ko.yml`)의 `jobs.<잡>.secrets` 의 `TELEGRAM_BOT_TOKEN`·`TELEGRAM_CHAT_ID` 항목에 **같은 이름의** 시크릿 표현식(`secrets.그 이름` 하나, 달러 기호와 이중 중괄호로 감싼 모양)을 넣어 넘기고, WF-13 은 그 자리 — 이 저장소 안의 재사용 워크플로(`uses: ./.github/workflows/…`)를 부르는 잡의 `secrets` 항목, 같은 이름·같은 시크릿 표현식 하나뿐 — 를 허용한다(`secrets: inherit`·다른 값을 그 이름으로 넘기는 것·다른 저장소의 워크플로로 넘기는 것은 오류). 불린 쪽 `on.workflow_call.secrets` 의 텔레그램 정의는 대문자 이름·`required`·`description` 만 두고 `required: true`가 아니어야 한다(필수로 두면 시크릿을 등록하지 않은 저장소에서 호출이 통째로 실패한다 — 알림은 보조). 러너 단계 `env` 두 줄은 공용 워크플로에 그대로 남아 그 값을 받는다. 시험 `TelegramReusableWorkflowTest`가 허용·거절 경계를 고정한다. ④ 저장소 시크릿은 모든 브랜치의 워크플로가 읽을 수 있어 `[공통] 텔레그램 알림 시험`은 `main` 에서만 실행한다(후속 후보: 두 값을 main 만 허용하는 Environment 시크릿으로 두고 단계에 `environment:` 를 다는 것 — 운영자의 등록 절차가 바뀐다).

**관측이 필요한 것**(실제 텔레그램을 호출하지 못했다): 시크릿 등록 뒤 `[공통] 텔레그램 알림 시험` 실행, 다음 새 글 1쌍의 알림(주소·버튼이 열리는지), 휴대폰 앱의 버튼(`url`) 동작. 텔레그램 공식 문서는 이 PC 에서 읽을 수 없어 한도·형식은 라이브러리 문서·공식 채널·소스로 확인한 값이다(근거: 2026-10-27 조사 보고).

## 4-6. 운영자 요청함 — AI 의 텔레그램 요청과 이슈 응답 (`pipeline/operator_loop.py`, 2026-10-28)

공용 PC 에서 운영자가 가끔만 들어오고 AI 는 GitHub 화면(PR 만들기·병합·Actions 실행·설정·시크릿·댓글)을 쓸 수 없어, 막히거나 결정이 필요할 때 **AI → 운영자**로 부탁하고 **운영자 → AI**로 답을 받는 길이다(운영자 지시 2026-10-28, 새 승인 채널 — [`SECURITY_GUARDRAILS.md`](./SECURITY_GUARDRAILS.md) G-S9). 표준 라이브러리만 쓰고 Python 3.10 에서 돈다. 운영자용 안내: [`인수인계/운영자_요청함_사용법.md`](../인수인계/운영자_요청함_사용법.md), AI 용: [`인수인계/요청함/README.md`](../인수인계/요청함/README.md).

```
AI(push 만 가능) ──요청 파일──▶ 인수인계/요청함/R-001_….md  (ai/claude/** 브랜치)
        │                                  │ push
        │                       [공통] AI 요청 텔레그램 알림 (ai-request.yml)
        │                                  ▼  python -m pipeline.operator_loop requests
        │                          운영자 휴대폰 텔레그램: 🔔 AI 요청 r001 · 병합 부탁 [요청 열기][PR 열기][답하기][사용법]
        │                                  │ 운영자가 New issue 메뉴에서 양식으로 답(소유자 계정)
        ▼                                  ▼
공개 REST 로 이슈를 읽음 ◀── 이슈 [답변] ─── [공통] 운영자 응답 접수 (operator-reply.yml, issues: opened·edited)
(운영자응답·운영자요청 라벨)        python -m pipeline.operator_loop ack → 라벨 + 접수 코멘트 한 번 + 텔레그램 ✅ 답변 접수
                                   (접수 뒤 이슈가 고쳐지면 edited → 접수 없이 텔레그램 ⚠️ 답변이 고쳐졌습니다 한 통만)
```

| 구성 | 파일 | 하는 일 |
|------|------|---------|
| 코어 | `pipeline/operator_loop.py` | 요청 파일 파서·새 파일 고르기·알림 보내기(`requests`), 응답 이슈 파서·접수 코멘트·GitHub REST(urllib)·접수(`ack`), 명령 줄(인자를 받지 않음) |
| 메시지 | `pipeline/notify.py` | `format_ai_request`·`notify_ai_request`(HTML, 소독·허용 주소 버튼)·`format_reply_received`·`format_task_received`·`display_id`·`display_text`(요청 번호를 운영자에게 보이는 꼴 `r001` 로) — 기존 알림의 소독·허용 주소·토큰 비노출·통 수 상한·실패 격리를 그대로 쓴다(새 HTTP 코드 없음) |
| 알림 워크플로 | `.github/workflows/ai-request.yml` | `push` + `branches: ['ai/claude/**']` 뿐(경로 필터 없음), 권한 contents 읽기, 시크릿은 마지막 단계 env |
| 접수 워크플로 | `.github/workflows/operator-reply.yml` | `issues: [opened, edited]` 뿐(`edited` 는 접수가 아니라 폰 알림 한 통 — 확인 032 ①·결함 D-437, 코드가 이벤트 종류로 가른다), 권한 issues 쓰기+contents 읽기, job `if` 로 소유자만(이중 방어) |
| 이슈 양식 | `.github/ISSUE_TEMPLATE/ai-answer.yml`(답변 양식 — 4-6-2)·`ai-task.yml`·`config.yml` | 제목 머리 `[답변] `·`[요청] `, 라벨 `운영자응답`·`운영자요청`(`blog-control` 아님), 항목 id·제목·선택지는 코드의 상수와 같다(검증기 FORM-1). 옛 R 번호용 답변 양식은 2026-11-16 확인 021 로 없앴다(TS-10) |

**요청 파일**: `인수인계/요청함/R-<세 자리>_<영문 소문자·숫자·하이픈>.md`. 앞머리는 파일 맨 앞 `---`…`---` 사이의 `키: 값` 한 줄들(YAML 해석기를 쓰지 않는다 — 블록·목록·앵커를 읽지 않는다): `id`(파일 이름의 번호와 같음)·`kind`(merge·run·confirm·decision·info)·`title`(80자)·`summary`(300자, 텔레그램 본문)·`urgency`(보통·급함)·`pr`(선택)·`created`(선택). 줄은 `\n` 으로만 나누고(U+2028 같은 문자로 줄을 위조하지 못하게) 닫는 `---` 는 첫 40줄 안에 있어야 하며 한 줄은 2,000자까지만 읽는다. 런타임은 모르는 키를 무시하고 긴 제목·요약은 보낼 때 줄여 알림을 잃지 않으며, 검증기(REQ-1)는 모르는 키·긴 값·id 불일치·중복 번호를 오류로 알려 올리기 전에 잡는다. 본문은 읽지 않는다(텔레그램에는 싣지 않고 버튼으로 연다).

**새 요청 파일 고르기**(`new_request_names`): 푸시마다 도는 워크플로가 같은 요청을 다시 알리지 않도록, 다음 둘을 **모두** 만족하는 `인수인계/요청함/` 바로 아래의 이름 규칙에 맞는 파일만 새 파일로 본다.
① **트리 차이** `git diff --diff-filter=A <기준> <AFTER>` 에서 '더해진' 것(수정만·이름만 바뀐 것은 빠진다). 기준은 `BEFORE_SHA` 이고, 새 브랜치 첫 push 처럼 전부 0 이면 `merge-base(origin/<기본 브랜치>, AFTER)` 다(`git rev-parse --is-shallow-repository` 가 `false` 가 아니면 기준을 믿을 수 없어 중단).
② **커밋 차이** `git log --diff-filter=A AFTER ^BEFORE --not --exclude=origin/<이 브랜치> --remotes=origin` 에서 더해진 것 — AFTER 에서 도달하지만 BEFORE 와 **이 브랜치 말고 다른 모든 원격 브랜치**(기본 브랜치 포함)에서는 도달하지 못하는 커밋이 더한 것. 그래서 main 을 이 브랜치에 합쳐도(main 이 가져온 요청 파일은 그 브랜치들에 있음), 이미 알린 다른 브랜치를 합치거나 거기서 새 브랜치를 만들어도 그 파일을 다시 알리지 않는다. 같은 내용의 리베이스·강제 push 는 ①이 거른다(BEFORE 트리에 이미 있음).
git 호출이 하나라도 실패하면(얕은 복제·사라진 BEFORE 커밋 등) **보내지 않고** `::warning::` 만 남긴다(중복·도배를 막는 쪽을 택했다). 브랜치 이름은 `ai/claude/` 뒤에 영문·숫자·`.`·`_`·`-` 조각(`/` 로 이어도 됨)만 받는다 — 한글·`+`·`@`·`#` 등이 든 이름이면 git 에 넘기지 않고 같은 경고로 끝난다. 트리 차이에는 있지만 커밋 차이로 걸러진 파일은 로그에 `다른 브랜치에도 있어 알리지 않은 요청 파일: R-001` 한 줄로 남긴다(`request_name_selection`, 독립 검증 N-1). 파일은 작업 트리가 아니라 push 한 커밋의 git 객체에서 읽는다(심볼릭 링크로 밖의 파일을 읽지 않게). 시험은 진짜 git 으로 위 흐름(이어 push·새 브랜치·main 합치기·리베이스·통합 브랜치)을 모두 돌린다.
**워크플로를 경로 필터 없이 브랜치만으로 거는 이유**: 공식 문서상 새 브랜치 첫 push 의 경로 필터 평가는 '가장 깊은 push 커밋의 조상의 부모'와의 두 점 비교로 확인할 수 있다. 그래도 모든 push 에서 도는 짧은 실행(새 파일이 없으면 한 줄 남기고 종료 0, 전송 0)을 감수하고 필터를 쓰지 않는 쪽이 더 안전하고 단순해 유지한다. 같은 그룹에서 **대기 중인 실행은 새 실행이 오면 취소되고**(GitHub 규칙) 취소된 push 의 요청 파일은 다음 실행이 알리지 못하므로, 동시 실행 그룹은 `ai-request-<커밋>` 로 push 마다 다르게 두었다(병렬로 돌아도 각 실행이 자기 push 범위만 보므로 중복이 없다).

**알림 메시지**: `🔔 AI 요청 r001 · 병합 부탁`(급하면 ` 🚨 급함`) / 제목(80자) / 요약(300자) / `관련 PR: #번호`(있을 때) / 확인·결정 종류에는 `답하는 법: 아래 [답하기] → 양식의 대상번호에 r001 (옛 번호 요청은 접수만 됩니다 — 승인은 AI 가 새 번호로 다시 묻습니다)` / 한 push 에 담지 못한 요청이 있으면 마지막 통에 `… 외 N건`. 제목·요약은 `safe_text`(비밀 모양 가리기·보이지 않는 문자·제어 문자 제거·한 줄로 접기·`://` 풀어 쓰기·HTML 이스케이프)에 더해 `@` 를 전각으로 바꿔 멘션 링크가 되지 않게 한다. 한 push 에 3통(`MAX_REQUEST_MESSAGES`), 한 실행(프로세스)에서 5통 상한(`notify.MAX_MESSAGES`)과 통 사이 1.1초는 그대로다. 버튼은 최대 4개(`요청 열기`=이 브랜치의 그 파일, `PR 열기`=`…/pull/<번호>`, `답하기`=`…/issues/new/choose`, `사용법`=기본 브랜치의 사용법 문서)이고 경로는 퍼센트 인코딩하며 `notify.allowed_url` 허용 목록을 통과한 주소만 버튼이 된다.
**요청 번호 표기**(2026-11-04 운영자 요청 — 이슈 #110 메모 '요청번호 작성 방법 수정 / r090 형태로 변경 - 삭제'): 운영자가 읽는 글(위 머리·`답하는 법`·접수 코멘트·텔레그램 접수 확인·이슈 양식·사용법)은 번호를 `r001`(소문자 r + 숫자 세 자리, 하이픈 없음)로 적고(`notify.display_id`), 안쪽 기록(요청 파일 이름 `R-001_….md`·앞머리 `id: R-001`·브랜치·J3 번호 규칙·`REQUEST_NAME_RE`·로그·실행 요약)은 정본 `R-001` 그대로다. 운영자가 양식에 쓰는 번호는 `r001`·`R001`·`r-001`·`R-001`·`r 001`(공백 한 칸) 어느 꼴이든 `normalize_request_id` 가 정본으로 맞춰 읽는다(전각 `ｒ`·다른 하이픈·자리 수 틀림·그 밖의 안쪽 공백·탭·줄 바꿈·보이지 않는 문자는 지금처럼 거절 — 정본 모양은 `REQUEST_ID_RE` 가 지키고, 정규화는 신뢰 판정 뒤에만). AI 가 쓴 제목·요약 속 번호는 `display_text` 가 같은 꼴로 보여 준다 — 요청 제목 맨 앞 꼬리표 `[R-001]` 은 `[r001]` 로, 인용 밖의 맨 `R-001` 은 `r001` 로 바뀌고, 「…」·『…』·백틱 인용 안과 제목 맨 앞이 아닌 `[R-001]` 꼴(PR·커밋 제목 — 운영자가 글자까지 같은 제목을 찾아 병합한다)·파일 이름 꼴은 그대로 둔다. 결정: 파일 이름·앞머리 `id`·브랜치까지 바꾸라는 요구는 없었다고 보고 안쪽 기록은 건드리지 않았다(다르게 이해했다면 운영자가 답하기에서 알린다). 양식 검사 FORM-1 은 요청 번호 칸의 placeholder·설명·안내 글이 `r001` 꼴인지 본다.

**응답 이슈 접수**: 이벤트는 `GITHUB_EVENT_PATH` 파일에서 파이썬이 읽는다(이슈 글이 `run:`·명령 줄·환경변수·`$GITHUB_OUTPUT`·워크플로 명령 어디에도 들어가지 않는다). 순서: ① **신뢰 판정** — `issue.user.login` 이 저장소 소유자(`GITHUB_REPOSITORY_OWNER`)와 같고(ASCII 영문 대소문자만 무시, 계정 이름 모양이 아니면 비교하기 전에 거절 — `ſhine88pc`·켈빈 기호 같은 글자로 흉내 내지 못한다) `author_association` 이 정확히 `OWNER` 여야 한다. 아니면 코멘트·라벨·텔레그램 없이 로그 한 줄로 끝난다 ② 제목이 `[답변]`·`[요청]` 이 아니면 접수하지 않는다 ③ 본문의 양식 항목 제목(`### 요청 번호`·`### 답변`·`### 선택`·`### 메모`, 새 일은 `### 해 주었으면 하는 일`·`### 끝났다고 볼 기준`·`### 긴급도`·`### 진행 범위`)으로 값을 읽고 **검증된 값만** 담는다: 요청 번호 정본 `R-` 와 숫자 세 자리(운영자가 쓴 `r001`·`R001`·`r-001`·`r 001` 과 앞뒤 공백은 `R-001` 로 맞춰 읽는다 — 이슈 #61 의 `r-002`, D-81, 2026-11-04 표기 변경; 신뢰 판정 뒤에만), 답은 양식의 선택지 전체 문구와 글자 그대로 같을 것(짧은 말로 바꿔 담음), 선택은 영문·숫자·한글 1~3자(아니면 '표시하지 않음'), 메모는 **글자 수만**. 본문의 항목 제목이 두 번 나오면(메모 칸에 `### 요청 번호` 같은 줄을 심은 시도) 양식 모양 문제로 거절한다 ④ 라벨(`운영자응답`·`운영자요청`, 없으면 만들고 붙임) ⑤ 접수 코멘트 **한 번**: 맨 앞 표지 `<!-- ack:v1 -->` 가 있고 **작성자가 `github-actions[bot]` 인** 코멘트가 이미 있으면 달지 않는다(낯선 사람이 표지를 흉내 내 접수를 막지 못하게, 코멘트는 첫 100개만 본다). 만들어졌는지 모호한 실패(응답 유실·5xx·429·연결 오류)는 같은 요청을 그대로 되풀이하지 않고 표지를 다시 찾아 있으면 달린 것으로 본다 ⑥ 텔레그램은 **이번에 코멘트를 새로 단 때만**(재실행에서 두 번 가지 않게). 요청 번호가 이 저장소 기본 브랜치의 요청함에 없으면 코멘트에 중립 사실 진술 한 줄('요청 번호 r007 은 AI 가 자기가 보낸 요청과 대조해 처리합니다(…정상일 수 있습니다)')을 더하고 접수는 한다(요청 파일은 병합 전 작업 브랜치에 있는 것이 보통이라 기본 브랜치에서 안 보이는 것이 정상일 수 있고, 그래서 '번호를 다시 확인하세요' 같은 말은 쓰지 않는다 — 독립 검증 N-2). `[요청]`(새 일)은 **접수만** 한다: T3 승인이 아니므로 코멘트·텔레그램에 '진행 범위'(논의·준비까지만 / 구현까지, T3 제외)만 적고 승인으로 읽힐 말은 쓰지 않는다(독립 검증 B-1). 양식 모양이 틀리면 고정 문구만으로 된 설명 코멘트를 한 번 달고 텔레그램은 보내지 않는다. 실패는 모두 `::warning::` 이고 종료 코드는 0(사용법 오류만 2)이다. (2026-11-16: 옛 R 번호용 `[답변]` 양식은 없앴지만, 이미 올라온 옛 형식 이슈(`### 요청 번호`)를 읽는 위 동작은 그대로다. 새 양식(`### 대상번호`)의 대상번호는 `parse_target` 이 정규화해 읽는다 — `19` → `019`.)
GitHub REST 는 `urllib` 만 쓴다: 토큰은 `Authorization` 헤더에만, 오류 문구는 HTTP 상태·클래스 이름·GitHub 가 준 짧은 설명(비밀 모양을 가리고 한 줄로 접은 것)뿐, 응답은 2MB·요청은 20초까지, 일시 오류(429·5xx·연결 오류)는 한 번 다시 시도한다.

**통제와 한계**

| 위협 | 통제 | 한계·미확인 |
|------|------|-------------|
| 낯선 사람이 공개 저장소에 이슈를 열어 승인을 위조 | 소유자 login + `OWNER` 둘 다(이벤트 값), 소유자가 아니면 아무 일도 하지 않음, 본문의 `author_association` 같은 글은 보지 않음 | 저장소 소유자가 조직이면 접수하지 않는다(개인 계정 저장소 전제) |
| AI 가 자기 자격증명으로 소유자 명의의 이슈를 만들어 스스로 승인 | G-S9 규칙(AI 는 자기 자격증명·push 용 토큰으로 이슈·코멘트를 쓰지 않는다), 위조 이슈도 접수 워크플로가 휴대폰에 `✅ 답변 접수` 를 보내므로 운영자가 알아챌 수 있음(사용법 5장) | **기술적으로는 막지 못한다**(이 PC 의 AI 세션은 push 용 자격증명을 갖고 있다) — 규칙과 탐지에 기댄다 |
| `[요청]` 양식을 T3 승인으로 오해 | `[요청]` 은 승인이 아니다(G-S9, 양식 안내·접수 코멘트·텔레그램이 '진행 범위'만 적고 FORM-1 이 안내 문장을 고정). T3 는 번호 있는 `decision` 요청 + `[답변]` | — |
| 필수 드롭다운이 첫 선택지를 미리 보여 줘 요청 번호만 쓰고 올려도 `승인` 이 됨 | `답변` 의 첫 선택지를 `보류` 로 두고 `default: 0` 으로 미리 선택(FORM-1 이 고정), 양식 안내·사용법에 '반드시 직접 고르세요' | 필수 드롭다운의 초기 표시를 공식 문서가 적지 않는다(미확인) — 그래서 어느 쪽이어도 안전한 값을 첫째로 뒀다 |
| 이슈·요청 파일의 글로 명령·알림 위조 | 글은 `run:`·명령 줄에 들어가지 않고(검증기 WF-14 가 `run` 에 GitHub 표현식을 금지), 코멘트·텔레그램에는 검증된 값만 | 메모 글자 수만 싣는다 — AI 는 이슈 본문을 직접 읽으므로 그 글은 **데이터**로만 쓴다(AGENTS.md) |
| 푸시 알림 워크플로로 시크릿 유출 | 시크릿은 단계 env 로만(WF-13·WF-14), 권한 contents 읽기, `pull_request_target`·`issue_comment`·`workflow_run` 금지, 토큰은 로그·요약·예외에 없음 | 저장소 시크릿은 모든 브랜치의 워크플로가 읽을 수 있다(쓰기 권한이 있으면 누구나 같은 길로 읽을 수 있음 — 기존 한계, G-C12) |
| 중복·도배 | 두 차이의 교집합·git 실패 시 전송 중단·한 push 3통·통 사이 간격 | 경로 필터를 쓰지 않아 푸시마다 짧은 실행이 생긴다. 같은 이름의 요청 파일을 서로 다른 두 브랜치가 따로(다른 커밋으로) 더하면 각각 알린다. **요청 파일을 가진 커밋이 든 두 브랜치를 한꺼번에 push 하면 둘 다 '다른 브랜치에도 있다'고 보고 아무도 알리지 못한다**(독립 검증 N-1 — 로그에 `다른 브랜치에도 있어 알리지 않은 요청 파일` 줄이 남고, 먼저 올려 알림 실행이 끝난 뒤 다음 것을 올리면 정상) |
| 접수 누락 | 코멘트 실패는 경고만(이슈는 그대로, AI 가 읽음), 응답 유실 시 표지 재확인 | AI 가 꺼져 있으면 다음 세션에서 처리한다. 이슈를 고치면 접수 확인은 다시 오지 않는다 |
| 이슈 수정 시스템과의 충돌 | 두 양식에 `blog-control` 라벨이 없고 제목이 `[페이지 수정]`·`[이미지 변경]` 이 아니라 `issue-edit.yml` 의 `if` 가 거짓(시험이 계산) | — |

**관측이 필요한 것**(실제 GitHub·텔레그램에서 한 번도 돌려 보지 않았다): 병합 뒤 ① 이슈 양식 둘이 New issue 목록에 보이는지(기본 브랜치에서만 읽힌다) ② `ai/claude/**` 에 요청 파일을 하나 push 했을 때 텔레그램 도착·버튼 주소(한글 경로 인코딩) ③ 새 브랜치 첫 push 에서 `before` 가 0 인 경우의 동작 ④ 양식으로 연 이슈에 접수 코멘트·라벨·텔레그램 ⑤ `GITHUB_TOKEN` 이 만든 라벨·코멘트가 다른 워크플로(확인 필요 모음 등)를 일으키지 않는지 ⑥ 이슈 본문이 양식 항목 제목 그대로(`### 요청 번호`)로 만들어지는지(파서가 이 모양에 기댄다) ⑦ 접수 코멘트의 작성자 login 이 `github-actions[bot]` 인지(아니면 멱등 검사가 같은 이슈의 재실행에서만 깨진다) ⑧ 소유자가 연 이슈의 `author_association` 이 `OWNER` 로 오는지(아니면 `접수하지 않음` 한 줄이 로그에 남는다) ⑨ `ai/claude/**` 브랜치를 지운 뒤 Actions 목록(삭제 push 에 알림 워크플로가 도는지·어떻게 보이는지 — 문서가 모호하다) ⑩ 필수 드롭다운 `답변` 이 `보류` 를 미리 선택해 보여 주는지.

**진행현황 요청하기 양식 `[현황]`**(2026-12-05, 운영자 확인 076 ①, 이슈 #329): 운영자가 지금 진행현황을 물을 때 New issue 에서 `진행현황 요청하기`(`.github/ISSUE_TEMPLATE/ai-status.yml`, 제목 머리 `[현황] `, 라벨 `운영자현황요청`, 필수 칸 없음 — 글 칸 `하고 싶은 말` 하나는 비워도 된다)를 올리면 같은 접수 워크플로(`operator-reply.yml` — 트리거·권한·job `if`·단계는 한 줄도 바뀌지 않았고 머리 주석만 늘었다)가 같은 `ack` 흐름으로 받는다. 위 ① 신뢰 판정은 `parse_reply` 와 같은 한 함수(`_owner_gate`)를 쓰고, ② 제목 판정은 `[현황]` 에서 `is_status_title` 이 한다(정확히 `[현황]` 이거나 `[현황] ` 로 시작 — GitHub 은 제목 끝 공백을 지우므로 양식이 채운 `[현황] ` 도 `[현황]` 으로 온다. `[답변]`·`[요청]` 의 머리 검사보다 엄격해 `[현황]진행`·앞 공백·전각 괄호·중간에 낀 `[현황]` 은 양식이 아니다). 그다음 `parse_status` 가 `Submission("status")` 를 돌려준다. **이슈 본문은 받지도 않는다**: 코멘트는 고정 문장(`접수했습니다 — 진행현황 요청.` + 승인·새 일이 아니라는 말 + 비밀 값 금지 한 줄)이고 폰은 이슈 번호와 고정 문장 한 줄(`format_status_received`)이라 제목·`하고 싶은 말` 의 글이 어디에도 되풀이되지 않는다. `[현황]` 은 승인이 아니고 새 일도 아니다 — 승인을 읽는 어떤 함수(`parse_reply`·`earlier_answer`)에도 들어가지 않는다(G-S9 그대로). 소유자가 아니면 코멘트·라벨·폰이 모두 없다. 접수 코멘트는 기존 `ACK_MARK` 멱등 규칙(봇이 단 표지만 인정)으로 이슈마다 한 번, 폰은 코멘트를 새로 단 때만 한 통이다. `edited` 는 `[현황]` 에는 아무것도 하지 않는다(확인 074 ② 아니요 — 로그 한 줄). 검증기: FORM-1 이 양식의 이름·제목·라벨·칸·안내 문장(`이 양식은 승인이 아니고 새 일을 시작하지도 않습니다`·`읽지도 되풀이하지도 않습니다`)을 못박고, CONTRACT-1 이 양식 셋(`[답변]`·`[요청]`·`[현황]`)의 제목·라벨을 접수 코드의 `title_kind`·`FORM_KINDS` 가 알아보는 것과 견준다. AI 의 답은 코드가 아니라 절차다 — 새 `[현황]` 이슈에는 진행 현황 알림(`P###`)으로 답한다([`AGENT_RUNBOOK.md`](./AGENT_RUNBOOK.md) J13). 위 표·순서의 '양식 둘' 설명은 이 양식을 더하기 전의 것이고 이 문단이 셋째 양식을 설명한다.

## 4-6-1. 텔레그램 수신 — 봇에게 온 운영자의 글을 이슈로 옮기는 예약 읽기 (`pipeline/telegram_inbox.py`, 2026-11-04)

운영자가 휴대폰 텔레그램에서 봇에게 글을 보내면 AI 에게 전해지게 하는 **운영자 → AI** 의 두 번째 길이다(첫 길은 §4-6 의 이슈 양식. 이슈 #119 의 질문과 요청 r103 에 운영자가 이슈 #120 으로 '① 예약 읽기' 를 승인했다). 웹훅·상시 서버 없이, 저장소의 자동 실행이 정해진 때마다 `getUpdates` 로 새 글을 읽어 이슈로 만든다. **접수일 뿐 승인이 아니다**(G-S10 — G-S9 는 바뀌지 않았다). 표준 라이브러리만 쓰고 Python 3.10 에서 돈다. 운영자용 설명: [`TELEGRAM_INBOX.md`](./TELEGRAM_INBOX.md).

```
운영자 휴대폰 텔레그램: 봇 대화창에 글 ──▶ (텔레그램이 확인하지 않은 글을 24시간 보관)
                                              │ getUpdates(limit 5·timeout 0·allowed_updates=["message"]·offset)
[공통] 텔레그램 수신 가져오기 (telegram-inbox.yml: 10분 예약·수동·ai/claude/** push)  python -m pipeline.telegram_inbox
   ① 허용 조건 → ② 소독 → ③ 같은 update_id 표지 검색(멱등) → ④ 이슈 만들기(한 번) → ⑤ 접수 확인(텔레그램) → ⑥ offset 확인
                                              ▼
공개 이슈 [텔레그램] …  (라벨 텔레그램수신 · 작성자 github-actions[bot] · 본문 맨 위 <!-- telegram-inbox:v1 update_id=… -->)
   ▶ AI 가 공개 REST 로 읽음(세 조건이 모두 있을 때만) ▶ 번호 있는 info 요청으로 접수 확인, 승인이 필요하면 번호 있는 decision 요청으로 다시 묻는다
```

| 구성 | 파일 | 하는 일 |
|------|------|---------|
| 코어 | `pipeline/telegram_inbox.py` | getUpdates 호출기(`Telegram`)·허용 조건(`read_update`)·소독(`neutralize`·`prepare_text`)·제목·본문·답변 후보(`build_title`·`build_body`·`answer_candidate`)·표지 검색·이슈 만들기(`list_inbox_issues`·`create_issue`)·한 번의 실행(`Inbox`)·명령 줄(인자를 받지 않음) |
| 재사용 | `pipeline/notify.py`·`pipeline/operator_loop.py` | 접수 확인·안내 답은 `notify.Notifier`(소독·허용 주소·토큰 비노출·통 수 상한·실패 격리), GitHub REST 는 `operator_loop.GitHub`(urllib), 요청 번호·답 낱말 읽기는 `normalize_request_id`·`ANSWER_OPTIONS` — **번호·답변 해석은 한곳이 진실이다** |
| 워크플로 | `.github/workflows/telegram-inbox.yml` | `schedule`(`*/10 * * * *`)·`workflow_dispatch`(입력 없음)·`push` `ai/claude/**` 뿐, 권한 `contents: read`·`issues: write`, job 하나(5분 이하), 동시 실행 그룹 `telegram-inbox`(취소 안 함), 시크릿은 마지막 단계 env |
| 검사 | `scripts/validate_repo.py` WF-15 | 위 모양을 허용 목록으로 대조하고 다른 워크플로가 이 모듈을 부르지 못하게 한다 |

**허용 조건은 하나다**(`read_update`): `message.chat.type == "private"` **그리고** `message.chat.id` 와 `message.from.id` 가 둘 다 `TELEGRAM_CHAT_ID`(정수)와 같을 때만 글로 본다(`True`·문자열 id 는 거절하고, 보낸 사람이 봇(`from.is_bot`)이면 현실에서는 없는 입력이지만 거절한다). 그 밖 — 다른 사람·그룹·채널·`edited_message`·`channel_post`·콜백·보낸 사람 없음 — 은 이슈를 만들지 않고 **아무 답도 하지 않으며** 읽은 것으로 확인해 치운다(다음 묶음을 막지 않게). 운영자 본인이 보낸 **글이 아닌 형식**(사진·음성·파일·보이는 글자가 없는 글)에는 `글만 받을 수 있어요` 한 줄로 답하고, `/start`·`/help`(`/start@봇이름` 포함)에는 사용법 한 단락으로 답한다 — 이 두 가지 답은 한 실행에 3통까지이고 넘으면 조용히 넘긴다.

**이슈 모양**: 제목 `[텔레그램] ` + 소독한 글의 첫 줄 앞 40자(넘으면 `…`), 라벨 `텔레그램수신`(없으면 `POST /labels` 로 만든다 — 422 는 이미 있다는 뜻이라 넘어간다. 만들 때 라벨이 조용히 빠졌으면 한 번 붙여 본다), 본문은 ① 맨 위 표지 `<!-- telegram-inbox:v1 update_id=번호 -->`(코드가 직접 쓴다) ② 안내(`접수일 뿐 승인이 아닙니다`·공개·비밀 금지) ③ 보낸 시각(텔레그램이 준 값, KST — 다른 곳에서 전달된 글이면 그 앞에 '운영자가 쓴 글이 아닙니다' 한 줄) ④ 인용 블록의 원문(3,000자까지, 넘으면 `…(이하 N자 생략)`) ⑤ 비밀을 가렸으면 그 사실 ⑥ 글이 요청 번호로 시작하면 '답변 후보' 한 줄과 '승인이 아니다' 한 줄(전달된 글에는 달지 않는다). 소독(`neutralize`)은 줄바꿈 꼴 통일·보이지 않는/제어/서식 문자(방향 제어·태그 문자 포함) 제거·`@`·`<`·`>` 전각 치환·글자 참조 모양(`&#64;`·`&lt;`)의 `&` 를 `&amp;` 로·빈 줄 3개 이상을 2개로 줄이기이고, 코드 펜스·마크다운 링크의 글자는 건드리지 않는다. 비밀 가리기(`Notifier.scrub`: 토큰·채팅 ID 글자 그대로 + 비밀 모양 패턴)는 **자르기 전에** 하고, 소독이 보이지 않는 문자를 지운 뒤에야 이어 붙는 비밀 모양을 놓치지 않게 소독 뒤에 **한 번 더** 한다. 큰 글은 앞 20,000자만 소독하고 나머지는 '생략' 글자 수에만 센다(1MB 글에도 정규식을 돌리지 않는다).

**답변 후보**(`answer_candidate`): 소독한 글이 요청 번호로 시작하면(`r103`·`R103`·`r-103`·`R-103`·`r 103` — `operator_loop.REQUEST_INPUT_RE`·`normalize_request_id` 그대로, 바로 뒤가 글자·숫자·밑줄이면 번호가 아니다) 이어서 답 낱말(`ANSWER_OPTIONS` 의 짧은 말), 선택(영문·숫자·한글 1~3자 또는 `A=2` 꼴), 메모 글자 수를 읽어 본문에 한 줄로 적는다. **참고용이다**: 이슈 하나·접수 확인 하나 외에 아무 호출도 일어나지 않고, 승인은 G-S9 의 `[답변]` 양식뿐이다.

**순서·offset 확인**: ① `getUpdates`(offset 없음) ② 글을 `update_id` 순서로 하나씩 처리 — 만들 글이 처음 나왔을 때 한 번 **표지 검색**(`GET /issues?labels=텔레그램수신&state=all`, 최근 것부터 100건씩 최대 3쪽, **작성자가 `github-actions[bot]` 이고 본문 맨 앞이 표지인 것만** 인정 — 낯선 사람이 표지를 흉내 낸 이슈로 진짜 글을 건너뛰게 만들 수 없다)을 하고, 같은 번호가 있으면 건너뛴다(앞선 실행이 확인 직전에 멈춘 경우) ③ 이슈를 **한 번만** 만든다(자동 재시도 없음 — 응답 유실·5xx·번호 없는 응답처럼 모호하면 같은 표지를 한 번 찾아 있으면 그 번호를 쓰고 없으면 실패로 올린다. 4xx 거절은 만들어지지 않은 것) ④ 접수 확인을 보낸다(실패해도 이슈는 남는다) ⑤ **글 하나를 끝낼 때마다** `handled` 를 올리고, 묶음을 끝까지 처리하면 `getUpdates(offset=handled+1)` 로 확인과 다음 묶음 읽기를 한 번에 한다(텔레그램은 offset 보다 작은 글을 '확인됨' 으로 치운다) ⑥ 실패하거나 이슈 상한(5건)에 닿으면 거기서 멈추고 처리를 끝낸 글까지만 `getUpdates(offset=handled+1, limit=1)` 로 확인한다 — 만들지 못한 글과 그 뒤의 글은 확인하지 않아 다음 실행이 다시 시도한다. 이슈 사이는 1초(`ISSUE_GAP_SECONDS`), 텔레그램 전송은 통 사이 1.1초(`Notifier`)이고 한 실행의 전송은 접수 확인 5 + 안내 답 3 = 8통(`MAX_MESSAGES`)까지다. 한 번에 받는 글은 5통(`UPDATES_LIMIT` — 낯선 사람이 엔티티로 부풀린 글이 몰려도 응답이 읽기 상한 4MB 를 넘지 않게 작게 둔다)이다. `getUpdates` 호출은 요청마다 15초 제한이고 429 는 `retry_after`(1~10초)만큼 기다려 한 번, 네트워크 오류·5xx 는 2초 뒤 한 번 다시 시도한다.

**오류 분류와 종료 코드**(`POLL_FAILURES`): 401·404(토큰)·409(`웹훅이 켜져 있음` 또는 다른 곳이 동시에 읽는 중)·400·403 은 **종료 1** — 실행이 빨갛게 되고 원인 안내 한 줄이 실행 요약에 남을 뿐 **이슈도 텔레그램 알림도 만들지 않는다**(같은 오류가 10분마다 되풀이돼도 알림이 폭주하지 않는다). 429·네트워크·시간 초과·5xx·읽을 수 없는 응답은 일시 문제라 `::warning::` 만 남기고 종료 0(초록)이다. GitHub 쪽 실패도 같다: 4xx(권한·거절)는 종료 1, 5xx·연결 오류는 경고와 종료 0. 시크릿이 없으면 `건너뜀(시크릿 없음)` 과 종료 0, `GITHUB_TOKEN` 이 없으면 읽지 않고 종료 0(텔레그램 글은 그대로 남는다). 모든 출력은 토큰·채팅 ID 를 한 번 더 지운 뒤 나가고, 오류 문구는 고정 문장·종류·HTTP 상태뿐이다(G-C12). 웹훅은 만들지도 지우지도 않는다.

**통제와 한계**

| 위협 | 통제 | 한계·미확인 |
|------|------|-------------|
| 낯선 사람이 봇에게 글을 보내 이슈를 도배·승인 위조 | 허용 조건(비공개 대화 + `chat.id`·`from.id` 둘 다 운영자), 허용 밖은 이슈·답 없음, 한 번에 5건, 텔레그램 글은 승인이 아님(G-S10) | 봇 이름을 아는 사람은 누구나 봇에게 보낼 수 있다 — 허용 밖 글은 읽고 확인해 치울 뿐 아무것도 남기지 않는다(대량이면 읽는 횟수만 늘어난다) |
| 텔레그램 글을 승인으로 오해·위조 | 이 채널은 G-S9 의 승인 채널이 아니다(문구 불변), 답변 후보는 참고용, AI 는 번호 있는 `decision` 요청으로 다시 묻는다 | AI 가 규칙을 어기면 코드로는 못 막는다(G-S9 와 같은 정책 의존) |
| 글 속 명령·HTML·가짜 표지·멘션 | 소독(위), 표지는 코드가 맨 위에 한 번, 표지 검색은 작성자 봇 + 맨 앞 표지만, `run:`·명령 줄에 글이 들어가지 않는다 | 마크다운 링크·이미지 문법은 쓴 그대로 보여 클릭 가능한 링크·외부 이미지가 될 수 있다(운영자 본인의 글을 그대로 보이게 한 선택) |
| 글에 섞인 비밀이 공개 이슈로 | 봇 안내·`scrub`(토큰·채팅 ID)·`mask`(비밀 모양)·가렸다는 표시 | 모든 비밀 모양을 알아보지는 못한다 → 폐기·재발급(§4 A). 이슈를 지워도 공개된 순간 유출로 본다 |
| 토큰이 로그·예외로 샘 | 예외는 분류만, 응답 본문·글 원문을 찍지 않음, 모든 출력 `scrub`, `requests`·`::add-mask::` 에 기대지 않음 | G-C12 와 같다 |
| 같은 글이 이슈 둘 | 표지 검색(열림·닫힘)·확인 순서·동시 실행 그룹 하나·만들기 재시도 없음 | 최근 300건 안에서만 찾는다. 라벨을 지우면 못 찾는다. 같은 그룹에서 대기 중인 실행은 새 실행이 오면 취소되지만 어느 실행이든 쌓인 글을 모두 읽는다 |
| 글을 잃음 | 만들지 못한 글은 확인하지 않아 다음 실행이 다시 시도 | 텔레그램은 확인하지 않은 글을 **24시간**만 보관한다 — 실행이 하루 넘게 멈추면 잃는다. **이슈 만들기가 계속 거절되면(권한·설정) 그 글 뒤의 글이 줄줄이 막힌다**(순서를 지키려고 앞에서 멈춘다 — 실행이 빨갛게 되어 드러난다) |
| 예약이 늦다 | — | 10분 간격 예약은 GitHub 사정으로 수십 분~수 시간 늦게 돈다(`ai/claude/**` push 와 수동 실행이 보완) |
| 웹훅·다른 읽는 곳과 충돌 | 409 를 구분해 종료 1 로 드러냄 | 웹훅 해제는 텔레그램 `deleteWebhook` 호출이고 이 워크플로는 웹훅을 만들지도 지우지도 않는다(필요 없으면 AI 에게 알려 해제를 맡긴다). 같은 봇을 두 곳에서 읽으면 한쪽이 막힌다 |
| 글만 받는다 | 사진·음성·파일은 한 줄 안내 | 글 속 숨은 링크 주소·서식은 가져오지 못한다 |

**관측이 필요한 것**(실제 GitHub·텔레그램에서 한 번도 돌려 보지 않았다 — 시험은 가짜 서버뿐): **첫 실제 실행은 병합이 아니라 이 파일이 든 `ai/claude/**` 가지를 push 하는 순간이다**(push 로 도는 실행은 push 한 커밋의 파일을 쓰고, 그때 보관 중이던 최근 24시간의 글이 공개 이슈가 된다 — AI 는 최종 가지를 push 하기 전에 운영자에게 알리고 시험·임시 가지는 push 하지 않는다). push 직후 ① 그 첫 실행이 보관 중이던 글을 주는지 ② 병합 뒤 예약 실행이 도는 시각과 실제 간격 ③ `GITHUB_TOKEN` 이 만든 이슈의 작성자 login 이 `github-actions[bot]` 인지(표지 검색·AI 읽기 조건이 기댄다) ④ `GITHUB_TOKEN` 이 라벨을 붙일 수 있는지(조용히 빠지면 추가 호출이 붙인다) ⑤ `GITHUB_TOKEN` 이 만든 이슈가 다른 워크플로(`ops-inbox.yml`·`operator-reply.yml`·`issue-edit.yml`)를 일으키지 않는지 ⑥ 한글 라벨 이름 필터가 이슈 목록 조회에서 동작하는지 ⑦ `push` 로 돈 실행이 시크릿을 읽는지 ⑧ 텔레그램이 `allowed_updates` 를 지키는지(코드도 한 번 더 거른다) ⑨ 429 의 `retry_after` 동작.

## 4-6-2. 알림 번호·표준 메시지 3종·새 답변 양식 (`pipeline/notify.py`·`operator_loop.py`, TG-STD — 운영자 승인 2026-11-06 계획 R-165)

운영자가 정한 알림 표준을 4-6 의 구조 위에 얹은 것이다. **워크플로의 트리거·권한·시크릿·허용 주소·수신 채팅은 한 줄도 바뀌지 않았고**(`ai-request.yml` 은 `python -m pipeline.operator_loop requests`, `operator-reply.yml` 은 `… ack` 그대로) `pipeline/` 코드·요청 파일 앞머리·이슈 양식·검증기·문서만 바뀌었다. 새 글·발행 대기·확인 필요 모음·검사 실패 같은 **자동 알림은 번호 없이 그대로**다.

| 구성 | 내용 |
|------|------|
| 번호(`notify.py`) | 진행 현황 `P001`(`kind: info`)·병합 요청 `M001`(`merge`)·사용자 확인 요청 **숫자만** `001`(`decision`·`confirm`·`run`). 유형마다 독립으로 늘고 세 자리 0 채움(999 다음 네 자리, 상한 9999, `000` 없음) — **표준 표기만 번호**다(앞에 0 을 더 붙인 `P0012`·`0003` 은 같은 번호가 두 글자가 되므로 거절, TS-21). `NOTICE_NO_RE`·`notice_type`·`notice_no_text`. 작업 식별자 `R-nnn`(파일 이름·`id`·브랜치·PR 제목)은 그대로이고 `work: R-160` 로 연결한다 |
| 앞머리(`operator_loop.py`) | `REQUEST_KEYS` 에 `no`·`work`·진행 현황 `at`·`now`·`changed`·`next`·`eta`·`waiting`·`check`·병합 `repo`·`target`·`pr_title`·`verify`·`state`·확인 `options`·`default`·`approve`. **`no` 가 있는 파일만** 새 규칙·새 모양을 쓰고, 요청 번호가 상수 `NOTICE_NO_REQUIRED_FROM_R`(`operator_loop.py` 한 곳 — TS-23)보다 작은 옛 파일은 옛 모양 그대로다. `title`·`summary` 는 새 파일에도 필수(옛 코드·GitHub 화면의 폴백) |
| 메시지(`notify.py`) | `format_progress`(머리 `📊 P012 · 진행 현황 · 11-06 12:07 기준 · 점검 …` + 5항목)·`format_merge_request`(`🔀 M007 · 병합 요청` + 병합 대상·저장소·**PR 제목**·검증 결과·상태)·`format_ask`(`🔔 003 · 확인 요청` + 내용·보기 ①~⑤·기본값·승인 보기·답하는 법)·`format_notice`(번호로 고름). 라벨·문장은 한글 고정이고 번호의 `P`·`M`·숫자만 영어 |
| 병합완료 확인(`notify.py`·`operator_loop.py`·`validate_repo.py`, 운영자 요청 2026-11-12 — D-310–D-319) | 새 요청 종류 `kind: merged`(라벨 `병합완료 확인`)는 운영자가 병합한 뒤 '제대로 됐는지'만 알린다. 앞머리 칸은 `id`·`kind`·`title`·`summary`·`created`·`no`·`result` 일곱 개뿐(`MERGED_ALLOWED`)이고 `no` 는 **확인하는 병합 요청의 `M` 번호**(새 번호를 먹지 않음 — `NOTICE_KIND_TYPES["merged"]` 도 `merge` 유형), `result` 는 `정상`·`이상`, `title` 은 `notify.merged_title` 이 정한 글(`[M050] 병합완료 확인 - 정상`)과 같아야 한다(`_merged_problem` — 번호 모양·`no_kind_mismatch`·금지된 칸 `foreign_key`·`bad_result`·`merged_title_mismatch`, 검증기만 summary 상한 `long_merged_summary` 정상 60자·이상 100자). 폰 글 `format_merged`: 정상 = 제목 한 줄, 이상 = 제목 + 사유 한 줄(긴급도·번호 줄·예상 완료·본문 없음)이고 단추는 `request_buttons` 가 정상 없음·이상 `요청 열기` 하나. 칸이 맞지 않아 런타임 읽기가 `notice_error` 로 돌려준 병합완료 확인은 옛 모양(제목·요약)이 아니라 `format_merged_unreadable` 의 고정 문구(요청 번호만)와 `요청 열기` 단추 하나로 보낸다 — `parse_request` 가 그런 파일의 제목·요약·번호·결과를 비워 돌려주고 `run_requests` 가 별도 로그 줄·경고로 알려, 틀린 제목이 폰에 `정상` 으로 나가는 일을 막는다(D-319). 사유(`summary`)에 `병합완료 확인` 글자가 있으면 `merged_summary_label` 로 거절한다. 한 요청 파일만 읽는 알림 실행은 짝을 확인하지 않고 번호 겹침 경고에서도 뺀다 — **짝(같은 `M` 번호의 `kind: merge` 파일)과 하나뿐 규칙은 검증기 REQ-1**(`merged_pairing_problems`)과 만드는 도구가 맡는다. 다른 종류의 폰 글·단추·요청 파일 판정은 이 변경 전과 바이트까지 같다(시험 `test_merged_notice_requests.py` 의 골든) |
| 접수 회신(`notify.py`) | `format_answer_received`(`✅ 답변 접수 003 → 선택 ②(이슈 #145)`·`→ 확인함 — 승인 아님(이슈 #N) · 번호가 요청과 맞는지는 AI 가 대조합니다`(접수는 번호가 실제 요청인지 모르므로 오탈자도 접수로 보인다 — AI 가 대조해 틀리면 폰으로 알린다)·`· 이전 답(이슈 #N)을 대체합니다`)·`format_answer_error`(`⚠️ 답변을 접수하지 못했습니다(이슈 #145) — 이유 한 줄. 새 이슈로 다시 올려 주세요.`) — 두 글 모두 번호는 `parse_target` 이 정규화한 값이다(`19` 로 써도 `019`). `format_issue_edited`(접수 뒤 이슈가 고쳐졌을 때 — `⚠️ 답변이 고쳐졌습니다(이슈 #145) — 소유자 계정이 고쳤습니다. 접수 때의 대상번호·선택과 달라졌을 수 있어 AI 가 다시 대조하며, 달라졌으면 승인으로 읽지 않습니다.`·`[요청]` 이슈는 `새 일 요청이 고쳐졌습니다 … 이 양식은 승인이 아닙니다`·고친 계정이 소유자가 아니면 `소유자 계정이 아닌 계정이 고쳤거나 알 수 없습니다. 본인이 고친 것이 아니면 알려 주세요.`)는 이슈 번호와 고정 문장뿐이다(확인 032 ①, 결함 D-437 — `run_edited`·`edit_changed`·`editor_is_owner`: 코멘트·라벨·GitHub 읽기와 쓰기 없음, 같은 글로 다시 저장은 알리지 않음) |
| 새 양식(`.github/ISSUE_TEMPLATE/ai-answer.yml`) | 메뉴 이름 `AI 확인 요청에 답하기(대상번호)`. 제목 `[답변] `·라벨 `운영자응답`(옛 양식과 같아 AI 의 읽기 절차가 그대로). 칸 `대상번호`(필수·input)·`선택`(드롭다운 `선택 안 함`(미리 선택)·①~⑤)·`내용`(textarea). 안내 글에 '`19` 만 써도 `019` 로 읽습니다' 가 있고 검증기가 그 글을 지킨다. 옛 R 번호용 양식은 2026-11-16 확인 021 로 없앴다(TS-10) |
| 읽기(`operator_loop.py`) | `answer_form_kind`(본문 `### 대상번호` = 새 양식·`### 요청 번호` = 옛 양식·둘 다 있으면 모양 오류)·`parse_target`(ASCII 숫자만 — 1–3자리는 앞을 0 으로 채워 세 자리(`19`→`019`)로, `1000`~`9999` 는 그대로 읽고 그 정규화한 번호를 코멘트·폰·'대체' 판정·AI 의 요청 번호 대조에 쓴다. `0`·`000`·앞 0 이 더 붙은 `0003`·다섯 자리 이상·전각 등 다른 문자의 숫자·부호·소수점은 거절·`r149` 꼴은 옛 요청)·`parse_choice`(`선택 안 함`·①~⑤·`2`·`2번`)·`answer_comment`·`earlier_answer`(같은 번호에 앞서 올라온 소유자의 새 양식 답을 REST 로 찾아 '대체' 로 알림) |
| 텔레그램 수신(`telegram_inbox.py`) | 세 줄 글(`대상번호: 001` / `선택: ②` / `내용: …`)을 '답변 후보(참고용)' 한 줄로만 인식 — **승인으로 처리하지 않는다**(G-S10). 번호·선택 읽기는 `operator_loop` 의 같은 함수 |
| 검증기 | **REQ-1**: 번호 모양·kind 와 유형 일치·유형별 칸·길이·PR 제목 안전·`default`≠`approve`·**같은 알림 번호 중복 금지**·요청 번호가 상수 `NOTICE_NO_REQUIRED_FROM_R` 이상이면 `no` 필요. **FORM-1**: 양식 둘(`ai-answer.yml`·`ai-task.yml`)과 `config.yml`(새 양식의 `선택 안 함` 미리 선택·`대상번호` 필수·예시 `019`·메뉴 이름·안내 글의 '`19` 만 써도 `019` 로 읽습니다') — 양식 파일이 저장소에 없으면 그 양식은 건너뛴다(파일을 지워도 검증기는 모르고 폰의 `답하기` 주소만 404 가 되므로 AI 가 양식 파일을 직접 지우지 않는다. 옛 R 번호용 양식은 2026-11-16 확인 021 의 승인으로 지웠고 FORM-1 에서도 뺐다) |

**승인의 효력**(G-S9 개정 — 한 문장은 모든 지침 파일에 같다): 소유자 login **그리고** `OWNER`, 새 양식에서는 대상번호가 AI 가 보낸 확인 요청 번호와 같고 선택이 그 요청 파일의 `approve` 보기와 같을 때만, **그 요청 파일에 적힌 항목에 한해** 승인이다. **대상번호만 올린 답은 '확인함'이고 승인이 아니다**(`선택 안 함` 이 미리 선택). `approve` 는 `default`(답이 없으면 진행하는 보기)와 같을 수 없다(침묵이 승인이 되지 않게). 새 양식에 쓴 옛 R 번호(`r149`)는 접수만 한다(옛 R 번호용 답변 양식은 2026-11-16 에 없앴으므로 옛 요청의 승인이 필요하면 AI 가 새 번호의 확인 요청으로 다시 묻는다). 대상번호는 `19` 처럼 짧게 써도 앞을 0 으로 채워 `019` 로 읽고(`parse_target`) **그 정규화한 번호**를 요청의 `no` 와 견준다. `[요청]`·빈 이슈·코멘트·요청서 파일·텔레그램 글은 접수만이다. 접수 워크플로는 요청 가지를 못 보므로(기본 가지만 체크아웃) 번호가 실제로 있는지·보기 수 안인지는 **AI 가 이슈를 읽을 때 확인**하고 틀리면 폰으로 정정 알림을 보낸다.

**런타임의 폴백과 거절**: 새 칸이 틀린 파일(유형 불일치·필수 칸 없음·시각 모양 등)은 알림을 잃지 않으려고 `title`·`summary` 의 **옛 모양으로 보내고** Actions 로그에 이유 한 줄과 경고(`NOTICE_FALLBACK_WARNING`)를 남긴다. 단 병합 요청의 **PR 제목은 글자 그대로**(`<code>` 안에 `&`·`<`·`>` 이스케이프만, 소독·`r090` 변환·`＠` 치환·200자 자르기 없음)여야 하므로 비밀 모양·제어·보이지 않는 글자가 있으면 **보내지 않고 경고**한다(`REFUSED`). 검증기는 200자 초과·그런 글자를 올리기 전에 오류로 막는다.

**번호를 정하는 법**: `인수인계/도구/work/next_notice_no.py` 가 main 과 모든 `origin/ai/*` 가지(+ 작업 폴더)의 `no` 최댓값 + 1 을 유형별로 구한다(J3 와 같은 방법, push 직전에 한 번 더). 카운터 파일·워크플로 계산(대안 B·C)은 쓰지 않았다 — 공용 파일 병합 충돌과 `contents: write`(G-C13 확대)가 필요해서다. 요청 파일은 지우거나 이름을 바꾸지 않아 번호가 단조 증가한다 — **요청 파일이 든 가지는 지우거나 강제 푸시·되돌림도 하지 않는다**(`next_notice_no.py` 는 가지 끝의 `no` 만 읽으므로 그러면 같은 번호가 다시 나올 수 있다 — 확인 번호는 늦은 답이 다른 질문에 붙는 안전 불변식이라 특히). 번호 모양은 표준 표기만 받고(TS-21) 도구는 읽을 때만 앞 0 이 붙은 옛 글도 세어 주며 만들 때는 늘 표준 표기를 낸다.

**알려진 한계**: ① 폰 모양(`<code>` 안의 `@`·주소가 링크가 되지 않는지·드롭다운 초기값·휴대폰 키보드의 원문자)은 실제 폰에서만 확인된다 — 첫 확인 요청 `001` 을 시험 겸용으로 쓴다. ② 요청 전용 가지가 옛 코드(main 에서 갈라진 낡은 가지)로 알림을 보내면 새 모양이 폰에 가지 않고 폴백(`title`+`summary`)으로만 전달된다 — 병합 뒤 main 에서 가지를 새로 만든다 — 그래서 **`no:` 가 있는 새 모양 파일은 요청 가지를 main 에서 새로 만든 뒤에만 올린다**(옛 가지의 옛 검증기는 새 칸을 REQ-1 `unknown_key` 오류로 보고, 옛 알림 코드는 제목·요약으로 전달한다). ③ 같은 번호를 두 주체가 동시에 고를 수 있다 — 검증기는 한 트리 안의 중복만 보고, 알림 실행(`other_files_with_notice_no`)은 새 파일의 번호를 다른 원격 가지의 **다른** 요청 파일이 쓰는지 `git grep` 으로 찾아 로그에 한 줄과 경고(`NOTICE_DUPLICATE_WARNING`)만 남긴다(알림은 이미 보냈고 이 조회의 실패는 무시한다).

**설계 결정(TS-n — 운영자 승인 계획 R-165 의 질문 Q1~Q10 은 답이 없어 모두 기본값)**

| 번호 | 결정 | 이유 |
|------|------|------|
| TS-1 | 번호 카운터는 요청 파일 앞머리 `no` + AI 계산 + 검증기 | 워크플로·권한 불변(G-C13). 번호표 파일은 병합 충돌, 워크플로 계산은 `contents: write` 가 필요 |
| TS-2 | 세 자리 0 채움, 999 다음 네 자리, 상한 9999, `000` 없음, 확인 번호 재사용 금지(Q1) | 폰에서 자리 수가 같아 혼동이 적고 1~2자리는 엉뚱한 번호로 읽히는 것을 막는다 (2026-11-16 후속: 이 이유는 알림에 보이는 번호 표기에 대한 것이다 — 운영자가 답에 쓰는 입력은 `19` 처럼 짧게 써도 앞을 0 으로 채워 읽는다, 확인 022·TS-21) |
| TS-3 | info=P·merge=M·decision/confirm/run=숫자, 자동 알림은 번호 없음(Q2) | 현황 알림이 R 번호를 소비하던 문제를 끊고 실행 부탁도 답이 필요한 확인 요청으로 합친다 |
| TS-4 | 폰의 R 번호는 소문자 `r090` 유지(Q3) | 11-04 운영자 요청 그대로, 기능 임의 변경 금지 |
| TS-5 | 현황 4시간은 코드가 아니라 세션 크론의 규칙(230분 이상·같은 내용 건너뜀·12시간 '변화 없음')(Q4) | 현황 알림을 보내는 워크플로가 없다 |
| TS-6 | 병합 요청 `verify` 는 한 줄 120자(Q5) | 폰에서 한눈에, 상세는 요청 본문 |
| TS-7 | 선택 기호 ①~⑤(최대 5개), 드롭다운, `2`·`2번`·`❷` 도 같은 보기, 6 이상·전각·문자는 버리고 접수만(Q6) | 휴대폰에서 원문자를 치기 어렵다. 틀린 선택이 승인 보기와 같아지지 않게 |
| TS-8 | 대상번호만 올린 답 = '확인함'(승인 아님)(Q7) | G-S9: 번호만 쓰고 올려도 승인이 되지 않게 안전값을 미리 선택 |
| TS-9 | 텔레그램에 직접 보낸 세 줄 글은 후보(참고)만(Q8) | G-S10 유지, 승인 규칙을 넓히려면 별도 승인·검증 |
| TS-10 | 옛 `[답변]` 양식은 이름에 `(이전 R 번호용)` 표시해 유지, 이번 구현에서 삭제하지 않음(Q9) — **2026-11-16 확인 021(운영자 승인, 이슈 #217)로 삭제했다**: 양식 파일 `ai-reply.yml`·검증기 FORM-1 의 옛 양식 항목·안내 글을 함께 고쳤고, 이미 올라온 옛 형식 이슈를 읽는 접수 코드는 그대로 남겼다 | 열린 R 결정 요청의 늦은 답. 삭제는 양식·검증기·시험을 함께 고치는 별도 변경(그 변경이 이것이다) |
| TS-11 | 새 양식 대상번호의 `r149` 꼴은 계속 옛 요청으로 **접수만**(Q10) — 2026-11-16 이후에는 옛 양식도 없어 옛 요청의 승인은 AI 가 새 번호의 확인 요청으로 다시 묻는 길뿐이다 | 옛 요청의 승인은 옛 양식의 `승인` 뿐이라 새 양식에 승인 낱말이 없다 |
| TS-12 | 런타임은 새 칸 오류를 옛 모양으로 폴백하고 PR 제목만 거절 | 알림을 잃지 않되 PR 제목은 글자 그대로만 |
| TS-13 | `pr_title` 은 따옴표를 벗기지 않고 이스케이프만 거친다 | 운영자가 글자까지 같은 제목을 찾는다 |
| TS-14 | `approve` 와 `default` 는 같을 수 없다 | 침묵이 승인이 되지 않게 |
| TS-15 | 오류 폰 회신은 새 양식(대상번호 있음)·섞임에만, 옛 양식·`[요청]`·번호 없는 글은 옛 동작(코멘트만) | 다른 기능 임의 변경 금지 |
| TS-16 | 같은 번호의 앞선 답은 REST(`creator=<소유자>`)로 찾아 '대체' 로 알린다(읽기 실패는 로그만) | 가장 나중 답이 이기게 하되 접수를 막지 않는다 |
| TS-17 | 상수 `NOTICE_NO_REQUIRED_FROM_R`(`operator_loop.py`) 이상의 요청 번호는 `no` 가 필요하고 그보다 작은 옛 파일은 옛 모양 그대로 통과한다 — 값은 요청 전용 가지의 옛 모양 최대 번호 + 1 로 두고(구현 중 옛 모양 R-168 이 올라와 한 번 올렸다) 병합 직전에 다시 맞춘다 | 옛 파일은 그대로 통과. 값을 문서에 적지 않는 이유는 TS-23 |
| TS-18 | 병합 요청의 저장소가 블로그가 아니면 `PR 열기` 버튼을 달지 않는다, 허용 주소 목록은 넓히지 않는다 | 같은 번호의 다른 저장소 PR 을 가리키는 것을 막는다 |
| TS-19 | 확인 요청의 `답하기` 는 `…/issues/new?template=ai-answer.yml`, 쿼리 미리 채우기는 쓰지 않는다 | 미리 채우기는 실제 GitHub 동작을 확인하지 못했다 |
| TS-20 | 알림 번호가 다른 가지의 다른 파일과 겹치면 알림은 그대로 보내고 로그 한 줄·경고만 남긴다(조회 실패는 무시) | 알림을 놓치는 것보다 낫고, 겹침은 AI 가 새 번호의 새 파일로 바로잡는다 |
| TS-21 | 알림 번호는 **표준 표기만** 번호다: 세 자리 `001`~`999`·네 자리 `1000`~`9999`(앞 0 금지). 앞에 0 을 더 붙인 `P0012`·`0003` 은 `notice_type`·`parse_target`·REQ-1·`parse_request` 가 모두(같은 함수) 거절한다. 도구 `next_notice_no.parse_no` 는 읽을 때만 넓게(앞 0 도 센다) 읽고 만들 때는 늘 표준 표기를 낸다(수정 1차). 2026-11-16 확인 022: 운영자가 쓰는 **입력**은 `parse_target` 이 `3`·`03` 처럼 짧은 ASCII 숫자를 앞 0 채움으로 표준 표기 `003` 에 맞춰 읽고 그 정규화한 번호로 견준다(`0`·`000`·`0003` 같은 표기 밖의 글자는 그대로 거절 — 알림 번호 자체의 표기 규칙은 바뀌지 않았다) | 같은 번호가 두 글자(`P012`·`P0012`)로 적히면 문자열 비교인 '유형별 중복 금지'·접수 대상번호 비교·겹침 경고가 모두 우회된다. 더 많이 세는 쪽이 안전하므로 읽기는 넓게 둔다 |
| TS-22 | 도구(`notice_tools.pr_title_problem`)의 PR 제목 점검은 런타임(`notify.pr_title_problem`)·검증기와 **같은 기준**이다: 비밀 모양은 `llm.mask` 가 글을 바꾸는지로(도구는 pipeline 을 불러 쓰지 못해 사본을 두고 시험이 원본과 비교), 비어 보이는 글자 8개(U+034F·115F·1160·17B4·17B5·2800·3164·FFA0)는 PR 제목에서만 거절한다(소독 목록은 그대로 — 다른 알림 불변). 비밀 모양 제목은 화면에도 되풀이하지 않는다(수정 1차) | 검증기가 거절하는 제목을 도구가 만들면 알림이 '보내지 않음'이 되어 병합 요청이 폰에서 조용히 사라진다. `monkey=banana` 처럼 낱말 일부가 걸리는 것은 안전한 쪽이라 그대로 둔다 |
| TS-23 | `NOTICE_NO_REQUIRED_FROM_R` 의 **숫자는 코드 한 곳(`operator_loop.py`)에만** 두고 문서는 상수 이름으로만 가리킨다 — 시험이 지침·문서에 낡은 숫자가 없는지 확인한다(수정 1차) | 병합 직전 코디네이터가 값을 올릴 때 문서 8곳을 같이 고치다 틀리는 일을 없앤다 |
| TS-24 | `make_request.py` 는 손으로 쓴 `no`(표준 표기·kind 와 유형 일치·요청함에 이미 있는 번호가 아님)와 손으로 쓴 `pr_title` 을 만들기 전에 검사하고, `pr_title` 자동 채움은 커밋 메시지의 **첫 줄만**(`--format=%B`) 쓴다. 도구가 정한 `@NO@` 번호는 겹침 검사를 다시 하지 않는다(수정 1차) | 푸시 뒤 REQ-1·알림 실행이 잡을 것을 미리 잡고, `%s` 가 첫 문단 두 줄을 이어 붙여 GitHub PR 제목(첫 줄)과 달라지는 것을 막는다 |
| TS-25 | 요청 파일이 든 가지는 지우거나 강제 푸시·되돌림도 하지 않는다 — 번호 재사용을 코드가 아니라 규칙으로 막는다(수정 1차) | `next_notice_no.py` 는 가지 끝의 `no` 만 읽는다. 확인 번호가 재사용되면 늦은 답이 다른 질문에 붙을 수 있어 특히 중요하다 |

## 4-6-3. 병합 부탁 PR 자동 만들기 (`.github/workflows/auto-pr.yml`, 운영자 확인 003 의 ② — 2026-11-06)

운영자의 병합 절차는 '휴대폰 → GitHub PC 버전 → 노란 배너 → Create pull request → 병합' 이었다. 이 워크플로는 **'PR 만들기' 단계만** 대신해 운영자가 병합 한 번만 누르게 한다. **병합은 하지 않는다.**

```
AI ── 병합 가지(ai/claude/M004-…, 한 커밋 `[M004] …`) push ──▶ [공통] 저장소 규칙·테스트 자동 검사 (guardrails.yml, 약 2.5분)
                         │ 같은 push
                         ▼
          [공통] 병합 부탁 PR 자동 만들기 (auto-pr.yml) — 30초마다 확인, 최대 40분
            ① 가지 이름·커밋 제목이 같은 번호(`M004`)이고 ② 이 가지의 PR 이 아직 없고 ③ 가지 끝이 아직 이 커밋이고
            ④ 검사가 성공이고 ⑤ main 위에 이 커밋 한 개뿐일 때만 ──▶ PR 만들기 (gh api POST — 병합 호출은 없다)
```

**`gh` 호출은 이 여섯 가지뿐이다**(시험이 글자 그대로 고정): ① `gh api repos/$REPO/git/commits/$SHA --jq .message`(첫 줄 = PR 제목, 나머지 = 본문) ② `gh pr list --repo … --head $BRANCH --state all --json number --jq length`(닫힌 것·병합된 것도 센다. 기다리기 전과 PR 만들기 바로 앞, 두 번 부른다 — 기다리는 사이 운영자가 직접 만들었을 수 있다) ③ `gh api repos/$REPO/git/ref/heads/$BRANCH --jq .object.sha`(가지 끝이 아직 이 커밋인가) ④ `gh api repos/$REPO/actions/workflows/guardrails.yml/runs?head_sha=…&event=push&per_page=5`(맨 앞 실행의 `상태:결론`) ⑤ `gh api repos/$REPO/compare/$BASE...$SHA --jq .ahead_by`(main 위 커밋 수, 정확히 1) ⑥ `gh api -X POST repos/$REPO/pulls -f title=… -f head=… -f base=… -F body=@파일`(유일한 쓰기).

**입력이 어디서 와서 어떻게 거르나(보안 점검 표)**

| 입력 | 어디서 오나 | 거름 |
|------|------------|------|
| `GH_TOKEN` | `github.token`(권한 contents 읽기·pull-requests 쓰기·actions 읽기) | env 로만 받고 로그·요약에 찍지 않는다. 병합에는 contents 쓰기가 필요한데 주지 않는다 |
| `REPO`·`BASE`·`SHA`·`CI_WORKFLOW` | GitHub 컨텍스트·고정값 | 쓰기 전에 정규식으로 모양 확인(`owner/name`·가지 이름·40자리 16진수·`*.yml`), 모두 0 인 값(삭제된 가지)도 거절 |
| `BRANCH` | 가지 이름(AI 가 정함) | 트리거 필터(`ai/claude/M###-*`·`M####-*`) + 스크립트 정규식 `^ai/claude/(M[0-9]{3,4})-[A-Za-z0-9._-]{1,80}$` — 밖이면 `gh` 를 한 번도 부르지 않고 경고 한 줄만 남긴다(가지 이름은 찍지 않는다) |
| 커밋 제목·본문 | AI 가 쓴 글 | `run:` 에 끼우지 않는다. 파일·따옴표 친 변수로만 다루고 `eval`·`bash -c`·백틱이 없다. 제목은 `[M번호] ` 로 시작·200자 이하·제어 문자 없음, 본문은 6만 바이트 이하. `-f title=`(글자 그대로)·`-F body=@파일` 로만 보내고 로그·요약에는 찍지 않는다 |
| GitHub 응답 | API | `--jq` 로 한 값만 꺼내 숫자·상태 낱말만 비교한다. 오류 원문은 파일에만 받고 분류(권한 없음·이미 있음·그 밖)만 쓴다 |

**끝나는 방식**: PR 을 만들었거나 만들지 않은 모든 경우가 **성공**(초록)이다 — 검사 실패·취소, 가지 끝이 바뀜, 이미 PR 이 있음, main 에 이미 들어 있음, 40분 안에 앞선 병합이 안 끝남, GitHub 응답을 연달아 5번 못 읽음, 저장소 설정(`Allow GitHub Actions to create and approve pull requests`)이 꺼져 권한 오류(403)를 받음. 이유는 실행 요약과 `::warning::`(고정 문장, 설정 경로 포함)에 남는다. 이 실행이 PR 화면에서 빨갛게 보이면 운영자가 검사 실패로 오해하기 때문이다.

**알려진 한계**: ① main 위가 아닌 가지(앞선 병합 전의 커밋을 품은 가지)는 앞 병합이 squash 되어도 `ahead_by` 가 1 이 되지 않아 PR 을 만들지 않는다 — 노란 배너로 만든다. ② 기다림은 최대 40분(블로그 검사는 약 2.5분이라 넉넉하다). ③ push 로 도는 워크플로는 push 한 커밋의 파일 그대로 돈다(`ai-request.yml` 과 같은 신뢰 경계) — 이 파일을 바꾸는 변경은 T3 로 다룬다(워크플로는 [CHARTER](./CHARTER.md) §5 표에서는 T2 인데, 이 파일은 PR 만들기 권한과 저장소 설정 한 줄에 닿는 보안 영역이라 운영자 승인 병합으로 올린다). 같은 이유로 이 변경이 병합되기 전에 만든 옛 가지에는 이 파일이 없어 돌지 않는다(병합 뒤 새 main 위에서 만든 가지부터). ④ **`GITHUB_TOKEN` 으로 만든 PR 에서도 `pull_request` 워크플로의 실행은 '승인 대기' 상태로 만들어진다**(GitHub 공식 문서 'When GITHUB_TOKEN triggers workflow runs' 와 이 저장소의 봇 PR #13 기록 — PR 을 만든 3초 뒤 두 실행이 만들어졌고 job 이 0개였으며 PR 을 닫자 failure 로 끝났다. 이 문서의 다른 곳에 '시작시키지 않는다(예상)'고 적힌 것은 그 기록과 맞지 않는다). 이 저장소에서는 `pr-scope-check.yml` 하나가 그렇게 되어(AI 브랜치 PR 은 job 이 건너뛰는 검사라 승인해도 할 일이 없다) PR 병합 상자에 '승인 대기' 배너가 보일 수 있고 확인 필요 모음(`approval_items`)이 '승인 대기(Approve and run)' 항목과 텔레그램 알림으로 올릴 수 있다 — 병합하면 그 실행도 사라질 것으로 본다(옛 관측은 봇 PR #13 을 닫았을 때 failure 로 끝난 것뿐이었다. **첫 관측(2026-11-07, 블로그 PR #148)**: 봇이 PR 을 만든 5초 뒤 `[공통] PR 변경 범위 검사` 실행이 job 없이 `action_required` 로 생겼다 — 예상대로이고, 병합 전 `mergeable_state` 는 `unstable` 이었지만 병합 가능으로 표시됐다. 병합 12초 전(01:58:35) 운영자 계정이 그 실행을 한 번 더 돌려(`run_attempt` 2 — 승인 단추인지 재실행인지는 공개 기록으로 구분되지 않는다) 두 번째 시도가 건너뜀(job `이슈 요청 범위 확인` 건너뜀)으로 끝났고, 병합 뒤 저장소에 `action_required` 실행은 0건이었다. **승인 없이 병합했을 때 이 실행이 사라지는지·남는지는 미관측이다.** 확인 필요 모음은 PR 이 열려 있던 동안 정기 실행이 돌지 않아(마지막 정기 실행 11-06 21:29, PR #148 은 11-07 01:58 병합) '승인 대기' 항목·텔레그램 알림이 실제로 생기는지도 미관측이다). **후속(DEFERRED, T2 묶음 — 이번 변경에서는 코드를 바꾸지 않았다)**: 확인 필요 모음의 '승인 대기' 안내문(`pipeline/inbox.py` 의 `approval_items` — "실행 화면의 'Approve and run workflows'를 누르면 시작됩니다")이 운영자 안내("승인 단추를 누르지 말고")와 정반대이므로, `ai/claude/M…` 가지 PR 의 승인 대기는 모음이 무시하거나 문구를 '눌러도 되지만 필요 없음' 으로 바꾸는 별도 T2 묶음을 병합 뒤 곧 이어서 한다. 검사(`guardrails.yml`)는 push 때 이미 끝나 있다(G-A11). PR 이 만들어지는 몇 초 동안은 이 워크플로 자신의 줄도 '도는 중'으로 보인다. 데스크톱 저장소에는 `pull_request` 로 도는 워크플로가 없어 해당 없다. ⑤ 저장소 설정을 켜는 것은 운영자 몫이다(AI 는 저장소 설정을 바꾸지 않는다). **블로그 저장소는 첫 관측에서 이미 켜져 있었다**(2026-11-07 — 권한 경고 없이 봇이 PR #148 을 만들었다). 데스크톱 저장소는 첫 관측 대기. ⑥ **PR 의 작성자가 `github-actions[bot]` 이 된다** — squash 병합 커밋의 작성자가 운영자 이름이 아니라 봇으로 찍힌다(관측함: 2026-11-07 병합 커밋 `23a3f89` 의 작성자는 PR 작성자인 `github-actions[bot]`, 커미터는 GitHub 이고 트리는 가지 트리와 같았다. 병합 단추는 운영자 계정이 눌렀다 — PR 의 `merged_by`). AD-2 는 이름에 `Copilot` 낱말이 든 계정만 에이전트로 보므로 걸리지 않을 것으로 보지만, 이 병합은 광고 표면을 바꾸지 않아 광고 표면 검사(AD-1·AD-2)가 봇 작성자를 만난 사례는 아직 없다 — 광고 표면을 바꾸는 병합이나 작성자를 읽는 도구는 그때 확인한다. ⑦ 병합 부탁을 보내지 않은 가지에도 검사가 초록이면 PR 이 만들어진다(다음 가지를 미리 올려 검사를 돌릴 때 열린 PR 이 둘 이상 보일 수 있다 — 병합할 것은 요청의 제목 하나뿐). 열린 PR 은 `[공통] 확인 필요 모음` 이 '병합 대기 PR' 로도 읽는다(작성자가 봇이어도 같은 규칙, `pipeline/inbox.py` 의 `pull_items`). ⑧ 읽기 호출 세 가지(가지 끝·검사 실행·`compare`)의 응답 모양은 구현 때 공개 REST 로 확인했다(2026-11-06). 쓰기(`POST …/pulls`)·`gh pr list`(GraphQL)·`[0-9]` 가지 필터는 가짜 `gh` 와 actionlint 로만 확인했다가 **첫 실행(2026-11-07 01:26, 가지 `ai/claude/M010-auto-pr-blog-1`)에서 관측했다** — 가지 필터가 맞아 실행이 시작됐고, 가드레일 검사가 끝난 13초 뒤 봇이 PR #148 을 만들었다(1커밋·14파일, 제목·본문 = 커밋 그대로, 실행 2분 45초·초록, 공개 주석에는 러너 이미지 공지 한 줄뿐이라 권한 경고가 없었다). 요청 전용 가지(`NO-MERGE-…`)에 요청 파일을 올린 01:54 의 푸시에는 이 워크플로가 돌지 않았다(그 푸시의 실행은 요청 알림·텔레그램 읽기·가드레일 검사 3건). 실행 요약의 문장은 로그인 없이 읽을 수 없어 확인하지 못했다. ⑨ **옛 가정이 남은 곳은 위 네 곳 말고도 있다** — `.github/workflows/ops-inbox.yml` 머리 주석(22·24행: 초안 PR 은 기본 토큰으로 만들어 그 이벤트가 오지 않는다)과 `pipeline/inbox.py` 의 초안 항목 설명 주석(920행 근처: 기본 토큰으로 연 PR 은 검사가 돌지 않는다). 기존 워크플로·코드는 이 변경에서 고치지 않았고 첫 관측 뒤 정정 묶음에서 함께 바로잡는다. ⑩ **포크 PR 에서는 돌지 않는다** — 이 워크플로는 이 저장소의 가지 push 에서만 시작하고, 포크에서의 push 는 포크 자신의 저장소에서 돌아 이 저장소의 토큰·권한을 쓰지 못한다(외부 기여 PR 은 사람이 만든다). ⑪ **PR 제목·본문은 첫 push 때의 커밋 제목·본문으로 고정**된다 — 같은 가지를 force-push 해 제목을 바꿔도 PR 이 이미 있으면 새 실행은 아무것도 하지 않으니 PR 화면에서 직접 고친다. ⑫ **커밋 제목·본문은 PR 로 그대로 공개**된다 — 비밀·키·개인 정보와 `@이름` 멘션(그 사람에게 알림이 간다)을 쓰지 않는다. ⑬ 코드를 바꾸지 않고 알려 두는 한계: 첫 호출들(커밋 메시지 읽기·첫 기존 PR 확인)과 PR 만들기(POST)는 일시 오류에 다시 시도하지 않고 경고 뒤 성공으로 끝난다(노란 배너로 만든다) · 403 은 저장소 설정 꺼짐이 가장 흔해 그렇게 안내하지만 다른 원인(호출 한도 등)과 구별하지 않는다(실제 403 문구는 설정이 켜져 있던 블로그 저장소에서는 볼 수 없어 미관측 — 데스크톱 저장소에서 보게 될 수 있다) · 마지막 기존 PR 확인과 PR 만들기 사이 몇 초에 가지에 새 커밋이 오면 앞 커밋의 제목으로 PR 이 만들어질 수 있다(같은 가지의 새 push 가 앞 실행을 취소해 드물다) · 시험이 못 잡는 변경이 일부 남아 있다(독립 검증이 마지막 방어). ⑭ 제목 길이 검사(`${#title}`)는 로캘에 따라 글자·바이트로 달라서(바이트로 세면 긴 한국어 제목이 '200자 초과'로 거절된다) 스크립트 첫머리에서 `export LC_ALL=C.UTF-8` 로 고정했고, 시험은 일부러 `LC_ALL=C` 로 돌려 지킨다. 러너(ubuntu)의 실제 로캘은 확인하지 못했다(미관측).

## 4-6-4. 병합 알림 자동화 — 병합 부탁·병합완료 확인을 GitHub 쪽에서 보내는 워크플로 둘 (`merge-ready-notice.yml`·`merge-confirm-notice.yml`·`pipeline/auto_notice.py`, 운영자 확인 031 의 보기 2 — 2026-11-23)

지금까지 병합 부탁(`[M###] 병합 부탁 — …`)과 병합 뒤 확인(`[M###] 병합완료 확인 - 정상|이상`)은 AI 가 요청 파일을 push 해서 보냈다(§4-6-2). 운영자가 'GitHub 쪽 새 알림 둘 추가' 를 승인해(확인 031 의 보기 2) 같은 알림을 워크플로가 자동으로 보낼 수 있게 했다. 롤아웃은 총괄 결정이다 — 운영자가 '프로그램 완성 뒤부터 AI 쪽을 바꾸겠다' 고 했으므로 **두 워크플로는 병합돼도 꺼진 채**다(켬 상태 파일). 앱 저장소용은 만들지 않았다(앱 저장소에는 텔레그램 시크릿이 없다 — 설계만 같게 두었다).

```
AI ── 병합 가지 push ─▶ [공통] 저장소 규칙·테스트 자동 검사(push, 가지) ─ 초록 ─▶ [공통] 병합 부탁 PR 자동 만들기(§4-6-3) ─ PR 만듦 ─ 끝남 ─▶ workflow_run
                                                                                                                                  ▼
                                                  [공통] 병합 부탁 알림 자동 보내기 (merge-ready-notice.yml)
                                                    ① 판정 job decide(시크릿 없음): 켬 상태 읽기 → off 면 끝 → env 값 거르기 → GitHub 읽기(GET) → 문장 → dry: 실행 요약 / on: 출력 send=yes + message=<base64 한 줄>
                                                    ② 발송 job send(needs: decide — send=yes 일 때만 시작, 텔레그램 시크릿 둘은 여기만): 켬 상태·문장(base64 를 풀어)을 다시 검사 → 평문 한 통
운영자 ── 병합 ─▶ main push ─▶ [공통] 저장소 규칙·테스트 자동 검사(main) ─ 끝남 ─▶ workflow_run ─▶ [공통] 병합완료 확인 알림 자동 보내기 (merge-confirm-notice.yml, 같은 두 job)
```

| 켬 상태(`pipeline/auto_notice.json` 의 `mode`) | 하는 일 |
|---|---|
| `off`(기본·병합 때의 값) | 판정 job 이 곧바로 끝나고 발송 job 은 시작도 하지 않는다 — GitHub 를 부르지 않고 시크릿은 어떤 러너에도 내려가지 않는다 |
| `dry` | 모든 계산을 하고 보낼 문장을 실행 요약(`$GITHUB_STEP_SUMMARY`)에만 남긴다 — 출력이 없어 발송 job 이 시작도 하지 않는다: 텔레그램 호출 0·시크릿 읽기 0(첫 관측용) |
| `on` | 판정 job 이 출력 두 줄(`send=yes`·`message=<base64 한 줄>`)을 남기면 발송 job 이 텔레그램으로 보낸다 |

파일이 없거나 읽지 못하거나 JSON 이 아니거나 키가 `mode` 하나가 아니거나 값이 셋 밖(대소문자·공백 포함)이면 `off` 다. 바꾸는 것은 별도 병합 부탁(T3). 병합된 PR 자신의 확인부터 새 값이 적용된다(두 워크플로는 기본 가지의 최신 커밋의 코드·값을 쓴다).

**병합 부탁**(`merge-ready-notice.yml`): 자동 PR 실행이 성공으로 끝났고, 이 가지의 열린 PR 이 하나이며(머리 커밋 = 실행의 커밋·작성 가지·대상 = 기본 가지·같은 저장소·초안 아님·제목이 `[M번호] ` 로 시작), 그 커밋의 push 검사 실행이 모두 끝나 성공(가드레일 포함, `skipped`·`neutral` 도 초록이 아님)일 때만 문장을 만든다(끝나지 않은 것만 남으면 20초 간격으로 세 번 더 본다). 문장: 제목 줄 `[M###] 병합 부탁 — <PR 제목에서 번호를 뺀 것 80자>`, 요점 줄(PR 본문 앞쪽에서 빈 줄·제목 줄·꼬리표(`Co-authored-by` 등)를 건너뛰고 글머리·강조를 걷은 최대 5줄×120자 — 전체 800자 안에서 앞쪽부터), `검사: 초록`, 고정 꼬리(`병합은 Pull requests 에서 제목 맨 앞이 [M###] 인 PR 하나만 하세요. 알림이 없는 열린 PR 은 아직 병합하지 마세요.`).

**병합 부탁 문장의 검사 정의 표시와 머리 커밋**(독립 감사 BA-S2 R2·N6, 결함 D-467): 병합 부탁 판정은 PR 의 변경 파일도 읽는다 — `GET /pulls/{번호}/files` 를 100개씩 세 쪽까지, 병합완료 확인과 같은 읽기이고 워크플로의 읽기 권한 셋 그대로라 `.github/` 는 바뀌지 않았다. 변경 파일에 `.github/`·`tests/` 아래의 것이나 `scripts/validate_repo.py`·`AGENTS.md`·`docs/SECURITY_GUARDRAILS.md` 가 하나라도 있으면(이름을 바꾼 파일은 옛 이름까지 센다 — `tests/` 밖으로 옮겨 시험을 지우는 길) `검사: 초록` 바로 다음 줄에 고정 한 줄 `⚠ 검사 정의가 바뀐 PR — 초록은 스스로 증명한 값입니다` 가 붙는다: push 로 도는 검사는 push 한 커밋의 파일 그대로 도므로 같은 PR 이 검사를 약하게 만들면 그 PR 의 초록은 약해진 규칙으로 낸 값이다. 머리 커밋 7자리는 알림이 만드는 모든 병합 부탁 문장에 붙는다(`머리 커밋 a1b2c3d — 병합 전에 PR 화면의 해시와 같은지 보세요` — 알림 뒤에 머리가 바뀌었는지 운영자가 병합하기 전에 견줄 수 있다). 이 두 표기는 자동 알림이 켜진 뒤에는 자동으로, 그 전에는 AI 가 요청 파일 `verify` 칸에 직접 적습니다(빠질 수 있으니 PR 화면의 변경 파일을 한 번 보세요) — 요청 도구는 두 표기를 자동으로 넣지 않는다. 두 줄은 800자 안에서 자리를 차지해 요점 줄이 뒤에서부터 빠질 수 있다. 변경 파일이 300개를 넘어 다 읽지 못하면 `too_large` 로 알리지 않는다. 읽기는 됐는데 변경 파일이 하나도 없는 것으로 오면 모양이 이상한 것으로 보아 `api_shape` 로 알리지 않는다(없음을 '검사 정의 안 바뀜' 으로 읽지 않는다). 한계: 변경 파일은 PR 머리를 확인한 바로 뒤(검사 실행을 기다리기 전)에 읽고 그 뒤에 머리가 바뀌는 틈은 위 머리 커밋 줄을 운영자가 견주는 것으로 닫는다. 검사 정의 목록 밖의 파일(루트의 파이썬 모듈·의존성 목록처럼 시험·검증의 동작을 바꿀 수 있는 것)은 이 표시가 잡지 못한다 — 목록은 `pipeline/auto_notice.py` 의 `CHECK_DEFINITION_FILES`·`CHECK_DEFINITION_DIRS` 두 상수이고 시험이 내용을 못박는다.

**병합완료 확인**(`merge-confirm-notice.yml`): main 의 가드레일 검사(이벤트 push)가 끝난 커밋의 제목이 `[M번호] ` 로 시작하고 그 커밋에 연결된 병합된 PR 이 정확히 하나일 때 확인한다 — ① 병합 커밋의 부모 수(squash 는 1, 병합 커밋 방식 2 도 허용하고 문장에 한 줄 적는다, 그 밖은 이상) ② 병합 커밋의 트리와 PR 머리 커밋의 트리가 같은지(같으면 '트리 일치', 다르면 main 이 앞서간 것이라 트리 비교를 빼고 변경 파일 수·이름 집합이 PR 과 같은지로 대신 확인하고 파일마다 blob 해시가 두 응답에 모두 있으면 내용까지 견준다(견줄 수 없는 파일이 있으면 문장에 '내용 비교 생략') — 다르면 이상) ③ 그 main 커밋의 가드레일 결론이 success(아니면 이상). 그 밖에 PR 이 병합됨·병합 커밋이 이 커밋·대상이 기본 가지·커밋 제목과 PR 제목의 번호가 같음을 본다. 문장은 정상이면 한 줄(`[M###] 병합완료 확인 - 정상`), 이상이면 그 줄 + 사유 한 줄(100자 안) — 둘째 줄부터의 글은 코드가 정한 고정 글(참고 둘·사유 여섯)뿐이라 발송 job 이 같은 목록과 견준다. 검사가 취소·건너뜀이면 판정을 미루고(병합 직후 봇의 글 커밋이 main 검사를 취소하는 때) 보내지 않는다.

**신뢰 경계**(`docs/SECURITY_GUARDRAILS.md` G-A13·G-A14): `workflow_run` 은 시크릿을 쥔 채 기본 가지의 파일로 도는 트리거이고 가지 이름·PR 제목·본문은 AI 가 쓴 글이다. 그래서 ① 이 저장소에서 `workflow_run` 은 이 둘뿐이고 검증기 WF-16 이 허용 목록으로 막는다 ② 체크아웃은 기본 가지 `ref` 를 명시하고 가지의 코드는 내려받지도 실행하지도 않는다 ③ 이벤트 값은 단계 env 로만 넘기고 `run:` 에는 GitHub 표현식이 하나도 없다 ④ 파이썬이 값의 모양을 거른다(가지 `ai/claude/M번호-영문`·커밋 40자리 16진수·제목 머리·200자·제어 문자·`@`·주소 모양·물결표·비밀 모양 — 제목에 걸리면 보내지 않고 본문 줄에 걸리면 그 줄만 뺀다) ⑤ 로그·요약에는 제목·본문 원문을 찍지 않는다(dry 의 보낼 문장은 거른 뒤의 값이라 예외) ⑥ 권한은 읽기 셋(쓰기 0)이고 job 은 둘 — 판정 job 에는 시크릿이 없고 텔레그램 시크릿은 발송 job 의 맨 끝 단계 env 에만 있으며 발송 job 은 판정 job 이 `send=yes` 를 낸 때만 시작한다(문장은 base64 한 줄 출력으로 넘어가고 발송 job 이 풀어 코드가 만드는 모양과 같은지 다시 검사한다) ⑦ GitHub 는 GET 만, 기존 클라이언트(`operator_loop.GitHub`)로 — 새 외부 접속·새 의존성·새 시크릿이 없다 ⑧ 텔레그램은 `notify.Notifier` 평문 한 통(소독·토큰 비노출·재시도 그대로).

**한계**: GitHub 에서 처음 도는 것은 병합 뒤라 이 PC 에서는 가짜 응답으로만 시험했다(첫 관측 전 미확인: `workflow_run` 필드 값·실행 기록의 `path` 꼴·`commits/{sha}/pulls` 연결 — 어긋나면 알리지 않고 요약에 남는다, 첫 관측은 `dry`. 다른 모습: 트리거 `workflows` 의 `*` 앞붙이 패턴(결함 D-428 — 시작 실패를 고친 뒤)이 `workflow_run` 칸에서도 한글 이름에 맞는지는 병합 뒤 첫 관측이 마지막 확인이다 — 안 맞으면 워크플로가 깨어나지 않아 **실행도 요약도 없이 조용하고**, 거절되면 `startup_failure` 가 또 보인다) · 중복은 막지 못한다(같은 커밋은 concurrency 그룹으로 한 줄로 세우지만 쓰기 권한이 없어 '이미 보냄' 표시를 남길 수 없다 — Re-run 은 한 번 더 보낸다) · 병합 직후 봇의 글 커밋이 main 검사를 취소하면 그 병합의 확인은 없다 · GitHub 응답 하나가 2MB 를 넘거나 변경 파일이 300개를 넘으면 읽지 못해 보내지 않는다 · 노란 배너로 직접 만든 PR 이나 자동 PR 실행이 실패한 가지는 병합 부탁 알림이 없다 · 점이 든 코드 이름은 주소 모양이라 그 줄이 빠진다(과잉 거절) · PR 은 `workflow_run.pull_requests` 에 기대지 않고 API 로 찾는다(그 배열은 일부 이벤트에서 빈다) · 앱 저장소 없음. 알림이 안 가는 쪽이 이상한 알림이 가는 쪽보다 낫다고 정했다(AI 의 요청 파일 알림이 병행한다).

시험: `tests/test_auto_notice.py`(켬 상태·거르기·문장·두 판정·두 job·전달·이음매·정적 성질)·`tests/test_merge_notice_workflows.py`(두 파일의 모양 + 변이)·`tests/test_workflow_run_rule.py`(검증기 WF-16)·`tests/test_validator_loader.py`(YAML 중복 키·대소문자)·`tests/test_merge_notice_docs.py`(문서).

## 4-7. Blogger 대표 사진 — 글 맨 위 Unsplash 사진 한 장 (`pipeline/main_image.py`, 2026-10-29)

Blogger **초안함 업로드·즉시 게시** 경로에서만, 글이 게이트를 통과한 뒤 AI 면책 문구를 붙이기 **전에** 파이프라인이 Unsplash 사진 한 장을 글 맨 위에 붙인다(운영자 요청 2026-10-29 "게시글 메인에 사진도 첨부", T2 + 워크플로 시크릿 전달 추가). 모델이 쓴 글에는 여전히 이미지·링크가 없다 — 프로필 `allow_links: false`와 게이트·프롬프트는 그대로이고, 사진 블록은 면책 문구처럼 게이트 **뒤에** 파이프라인이 붙인다: `final_html = 사진 블록 + 줄바꿈 + (모델 글 + 면책 문구)`. 표준 라이브러리와 `pipeline` 모듈만 쓰고, 가져오는 순간 환경변수를 읽는 `generator.py`는 가져오지 않는다.

| 단계 | 하는 일 |
|------|---------|
| 조건 | `platform: blogger` · 전달 방식 `draft`·`publish` · 연습 실행 아님 · 그 블로그 `secrets`에 `unsplash_key` 역할이 있음. 연습 실행은 `[DRY_RUN] 대표 사진 단계는 건너뜁니다(외부 호출 없음)` 한 줄만 낸다. 저장소 파일에만 저장·초안 패키지(티스토리·네이버)는 Unsplash를 부르지 않고 출력도 예전과 같다 |
| 검색어 | 같은 LLM 호출 객체(용도 라벨 `image-queries`)에게 제목·라벨을 주고 **영어 검색어 3개**를 JSON `{"image_queries": [...]}`로 받는다(코드 펜스 허용, 영어 글자만 있는 60자 이하만 받음). 호출·JSON이 실패하면 영문 제목·라벨로 만든다 — 한글뿐이면 검색어가 없어 건너뜀(`NO_QUERY`). Gemini 호출이 글당 **1회 늘어난다** |
| 검색 | `GET api.unsplash.com/search/photos`(가로·`content_filter=high`·10건, 머리글 `Authorization: Client-ID <키>`·`Accept-Version: v1`)를 검색어마다 한 번(최대 3회). 이 블로그 이력의 **마지막 30개 항목**(`image` 칸)에 없는 첫 사진을 쓴다. 호출 오류(한도·네트워크·응답 이상)는 다음 검색어를 시도하지 않고 멈춘다 |
| 검사 | 사진 주소는 https·호스트 정확히 `images.unsplash.com`·`/photo-<id>`만 받아 `?w=1080&q=80&fm=jpg&fit=max&auto=format`로 정규화하고(Chance의 `build_image_url`과 같은 방식 — 질의의 `ixid` 는 올바른 모양일 때 `?ixid=<값>&w=1080&…` 로 맨 앞에 남기고 틀리면 빼고 계속한다, §4-8), 작가 링크는 https·호스트 정확히 `unsplash.com`·`/@사용자`만 받는다. 이름·설명은 보이지 않는 문자를 지우고 80·150자로 자른 뒤 `html.escape`. 하나라도 어긋나면 그 사진을 쓰지 않는다 |
| 호출 | 사진을 쓰기로 하면 `links.download_location`(호스트가 정확히 `api.unsplash.com`일 때만)을 **한 번** 부른다(Unsplash API 지침, 실패 무시). 키는 리다이렉트를 따라가지 않는 머리글로만 보내고 응답이 알려 준 낯선 주소로는 보내지 않는다 |
| 블록 | 가운데 정렬 `<div>` 안의 `<img>`(`alt` = Unsplash 설명, 없으면 글 제목) + 작은 글씨 `Photo by <작가> on Unsplash`(두 링크에 `utm_source=chanceblog&utm_medium=referral`, `rel="noopener nofollow" target="_blank"`) |
| 기록 | 이력 항목의 `image`(사진 ID — 사진을 붙인 실행에만), 로그 `[<블로그 key>] 대표 사진: <ID> (Photo by <작가>)`, 실행 요약 `대표 사진: 있음 — …`·`Unsplash 남은 호출: N회(시간당 한도 M회)`(응답 머리글이 있을 때). 저장소 초안 사본에도 같은 HTML이 들어간다 |

**실패 정책**: 어떤 문제(키 없음·검색 실패·호출 한도·결과 없음·주소 검사 탈락·예기치 않은 예외)가 있어도 **사진 없이 글을 올린다** — 예외·`::error::`·`::warning::` 없이 로그 한 줄 `[IMAGE] 건너뜀: <코드>`와 요약 `대표 사진: 없음(<코드>)`만 남기고, 종료 코드·이력 상태·올라가는 글은 사진 단계가 없던 때와 같다. 코드는 `main_image.REASONS`(`NO_KEY`·`BAD_KEY`·`NO_QUERY`·`NO_RESULT`·`UNSAFE_URL`·`HTTP_401`·`HTTP_403`·`HTTP_429`·`HTTP_5XX`·`HTTP_OTHER`·`TIMEOUT`·`NETWORK`·`BAD_JSON`·`BAD_RESPONSE`·`UNEXPECTED`)이고 뜻은 [`ACTIONS_GUIDE.md`](./ACTIONS_GUIDE.md) 6-3에 있다. 고정 사진 풀(Chance의 `IMAGE_POOL`)로 대신하지 않는다 — 엉뚱한 사진보다 글만 있는 편이 낫다. 외부 문구(오류 본문·응답 글)는 로그에 옮기지 않고, 사진 ID·작가 이름은 비밀을 가리고 한 줄로 접어서만 쓴다.

**시크릿 전달**: 레지스트리 `PLATFORMS["blogger"]["optional_secrets"] = ["unsplash_key"]`, 두 Blogger 블로그의 `secrets.unsplash_key = UNSPLASH_ACCESS_KEY`(Chance와 같은 GitHub 시크릿 — `shared_secrets`에 등록). 래퍼 `blogger-en.yml`·`blogger-ko.yml`이 `secrets:`의 `PIPELINE_SECRET_UNSPLASH_KEY` 항목에 `secrets.UNSPLASH_ACCESS_KEY` 표현식을 넣어 명시해 넘기고(`secrets: inherit` 금지), 공용 `blogger.yml`이 선택 시크릿으로 받아 러너 단계 `env`로 준다. 검증기 **REG-6**이 래퍼의 매핑을 레지스트리와 대조한다(레지스트리에 역할이 있는데 래퍼가 빠뜨리거나 다른 이름을 넘기면 오류). 선택 역할이라 값이 없어도 `missing_secret_roles`·게시용 시크릿 점검(종료 2)에 걸리지 않고, `resolve_secrets`가 `secret_values`(오류 문구에서 글자 그대로 가릴 값)에 포함해 로그·요약·이력에 나오지 않는다. `pipeline/plan.py`의 매트릭스는 그대로다.

**끄려면**: 그 블로그 항목의 `secrets`에서 `unsplash_key` 한 줄을 빼고, 같은 블로그 래퍼의 `PIPELINE_SECRET_UNSPLASH_KEY` 줄도 함께 뺀다(REG-6이 둘이 같아야 통과시킨다). 그 블로그는 사진 단계를 쓰지 않아 로그·요약에 아무 줄도 남지 않는다. GitHub 시크릿 `UNSPLASH_ACCESS_KEY`를 지우는 것은 끄는 방법이 아니다 — Chance의 이미지 검색도 멈추고, Blogger는 매 실행 `NO_KEY` 한 줄만 남긴다.

**관측이 필요한 것**(실제 Unsplash·Blogger를 한 번도 호출하지 못했다): ① 첫 실제 실행의 응답 모양(`urls.raw`·`user.links.html`·`links.download_location`)이 가정과 같은지 — 다르면 `UNSAFE_URL`·`BAD_RESPONSE`로 사진 없이 올라간다 ② Blogger가 초안의 `<img style>`·`<div style>`·`target`·`rel`을 그대로 두는지(Blogger 화면에서 확인) ③ 호출 한도 — 앱이 데모 상태라면 시간당 50회이고 Chance와 나눠 쓴다(한 실행은 검색 최대 3 + download 1회). 앱 상태는 운영자가 Unsplash 개발자 화면에서 확인해야 한다(`docs/analysis/2026-10-25_publish-readiness.md`, 미확인) ④ (2026-11-04 해결) Unsplash API 지침은 사진 주소의 `ixid` 를 크기를 바꿔도 남기라고 해서 Blogger 도 Chance 처럼 올바른 `ixid` 는 남긴다(§4-8, 원문 2026-11-03 확인). `ixlib` 는 지침에 없어 남기지 않는다 ⑤ Blogger가 목록·검색 설명의 발췌를 본문 첫 글에서 만든다면 맨 위의 `Photo by …` 줄이 발췌가 될 수 있다(미확인 — 첫 초안에서 Blogger 화면으로 확인).

## 4-8. Chance 사진 출처 표시와 ixid — 작가·Unsplash 한 줄과 추적 값 유지 (`generator.py`·`pipeline/unsplash_credit.py`, 2026-11-04)

Unsplash API 지침(2026-11-03 원문 확인)은 ① API 가 준 사진 주소의 `ixid`(앱의 사진 조회 보고용 추적 값)를 크기 등을 바꿔 쓸 때도 **남기고** ② 사진을 보여 줄 때 작가와 Unsplash 를 밝히고 작가 프로필 링크를 걸며 ③ Unsplash 로 가는 링크에 `?utm_source=앱이름&utm_medium=referral` 을 붙이고 ④ 사진을 쓰기로 했을 때 `download_location` 을 부르라고 한다(사진은 API 가 준 주소를 핫링크한다). Blogger 는 ②③④를 처음부터 했고(§4-7) ①이 빠져 있었으며, Chance 는 ①②③이 빠져 있었다(④는 `trigger_download` 가 했다). 운영자가 R-085 에서 고치는 것을 승인했다(2026-11-03, 등급 T2 — 외부 응답을 글에 넣는 생성 엔진). 공용 규칙은 `pipeline/unsplash_credit.py`(표준 라이브러리만·입출력 없음)에 있고 Chance·이슈 수정·Blogger 가 같이 쓴다.

| 단계 | 하는 일 |
|------|---------|
| 검색 응답 읽기 | `search_unsplash` 가 결과마다 `urls.raw` 에서 `ixid` 를 읽어 새 주소를 `…/photo-<id>?ixid=<값>&auto=format&fit=crop&w=1000&q=80` 으로 만든다. 값이 영숫자·`_`·`-`·`=` 1~200자이고 하나뿐일 때만 남기고, 아니면 빼고 계속한다(글 발행은 막지 않고 로그에 `[IXID]` 한 줄). 만든 주소는 **검색 경로에서도** `photo_url_ok`(https·호스트가 정확히 `images.unsplash.com`·경로 `/photo-<번호>`)로 검사한다 — 어긋나면 그 사진은 기록 없이 버리고 개수만 로그 한 줄(`[참고] 사진 주소가 허용된 형식이 아니어서 쓰지 않은 사진: N장`)이다. 처음 판에는 이 검사가 고정 목록 조회 쪽에만 있어서 이미지 확인(HEAD)이 허술하면 검색 응답의 낯선 호스트·경로가 글에 들어갈 수 있었다(독립 검증이 찾은 구멍 ③). `links.download_location` 은 키가 실려 가는 주소라 `safe_download_url`(https·호스트가 정확히 `api.unsplash.com`·경로 `/photos/<id>/download`)을 통과한 것만 `_download_locations` 에 적는다 — 값이 있는데 어긋나면 그 사진은 쓰지 않고(`_credits`·`_download_locations` 어느 쪽에도 적지 않고 앞선 응답이 남긴 낡은 값도 지운다) 고정 문구 한 줄(`[참고] 사용 알림 주소가 올바르지 않은 사진은 쓰지 않습니다`)만 남기며, 값이 아예 없으면(없음·빈 글) 사진은 쓰되 알림 호출만 없다(구멍 ②). 검사 순서는 주소 만들기 → 주소 검사 → 사용 알림 주소 검사 → 작가 읽기(`user.name`(없으면 `user.username`)·`user.links.html` — 검사·정리를 통과한 것만 기록부 `_credits[image_key(주소)]` 에 적는다) → 기록이고, 모두 통과한 뒤에만 기록한다. `image_key` 는 호스트+경로 그대로라 중복 판정과 이력(`history.json`, 구조 그대로)은 달라지지 않는다 |
| 사진 고르기 | `pick_images` 는 기록부에 작가 출처가 없는 사진을 쓰지 않는다(새 글·이미지 교체 모두). 건너뛴 장수는 로그 한 줄(`[참고] 작가 출처 정보가 없어 쓰지 않은 사진`) |
| 키가 가는 길 | 검색·고정 목록 조회·사용 알림 세 요청은 모두 `_api_request` 하나로 만든다. 키(`Authorization: Client-ID …`)는 리다이렉트를 따라가지 않는 머리글(`add_unredirected_header`)로만 싣는다 — 응답이 다른 호스트로 보내도 새 요청에 키가 복사되지 않는다(시험이 진짜 urllib 의 리다이렉트 처리를 거쳐 확인한다). 키는 요청 주소(질의)·로그·예외 글에 들어가지 않고, 사용 알림은 기록된 주소를 부르기 직전에 `safe_download_url` 로 한 번 더 거른다(기록부에 어떻게든 나쁜 값이 들어와 있어도 요청이 나가지 않는다). §4-7 의 Blogger 와 같은 규칙인데, 이 절의 처음 판(2026-11-04 오전)에서는 Chance 의 검색·사용 알림이 키를 일반 머리글로 보내 리다이렉트를 따라갔고 알림 주소를 검사하지 않았다 — 독립 검증이 찾아 같은 날 고쳤다 |
| 출처 줄 | 새 글은 본문의 이미지 줄(`![Thumbnail](https://images.unsplash.com/photo-…)`) **바로 다음 줄**에 `*Photo by [Jane Doe](https://unsplash.com/@janedoe?utm_source=chanceblog&utm_medium=referral) on [Unsplash](https://unsplash.com/?utm_source=chanceblog&utm_medium=referral)*` 꼴의 한 줄(작가 이름과 프로필 사용자만 사진마다 다르다 — 영어 한 가지 문구라 한국어 글도 같다, 일반 마크다운 문단 하나, 원시 HTML 없음)을 넣는다. 작가 이름은 보이지 않는 문자·제어 문자·Liquid 가 읽는 중괄호를 지우고 80자로 자르고 마크다운 특수문자(대괄호·소괄호·꺾쇠·별표·밑줄·백틱·세로줄·샵·역슬래시)를 이스케이프한다. 프로필은 https·호스트가 정확히 `unsplash.com`·경로 `/@사용자` 만 받는다(Blogger `main_image` 의 `_plain`·`safe_author_url` 과 같은 수준) |
| 위조 방지 | `credit_markdown` 이 쓸 수 있는 줄만 '우리 줄'이다 — 꼬리(`CREDIT_MARKER`)와 틀이 맞고, 이름 칸을 풀어 다시 쓴 줄과 글자까지 같아야 한다(이름에 이스케이프되지 않은 마크다운·HTML·보이지 않는 문자·중괄호가 있거나 80자를 넘는 흉내 줄은 우리 줄이 아니라서 사후 검증도 통과시키지 않는다). 모델이 쓴 본문에 우리 줄이 있으면 모두 지우고 우리가 만든 한 줄로 덮어쓴다(모델 출력은 데이터). 이 줄은 글의 `description` 으로 뽑히지 않는다. 몇 번을 해도 결과가 같다(멱등) |
| 이미지 교체 | 생성기의 이미지 교체(`chance-fix-images.yml` → `apply_image`)와 이슈 수정(`pipeline/edits` — 운영 선택기가 주소와 함께 출처 줄을 돌려주고 `ops.apply_image` 가 넣는다)은 옛 출처 줄을 지우고 새 줄을 새 이미지 줄 바로 다음에 넣는다. 사후 검증 `checks.verify_image_change` 는 '주소만 바뀐 것'에 더해 **우리 모양의 출처 줄 교체**(하나뿐·새 이미지 줄 바로 다음)를 허용한다(허용 범위를 넓힌 것 — 호스트·경로 제한은 그대로). 허용 주소 형식(`checks.image_url_problem`)은 고치지 않았고 실제 `ixid` 값(`?ixid=…&auto=format…`·`%3D` 포함)을 받는 것을 시험으로 확인했다. **PR 범위 검사**(`scope_check.check_pull`)는 이미지 교체 PR 의 작가 출처 줄이 이전 글과 달라졌으면(바뀜·새로 생김·사라짐 — `credit_lines` 로 비교) ✅ 통과가 아니라 **⚠️ 확인 필요**로 내고 이전 → 이후 줄을 코멘트의 코드 블록에 싣는다. 이름 칸은 Unsplash 응답에서 온 외부 글이라 이스케이프·길이 제한은 링크·코드 주입을 막을 뿐 '이름이 진짜'라는 증명이 아니다 — 평문이면 영어 스팸·사기 문구·평문 주소·이모지도 우리 줄 모양이어서 `verify_image_change` 는 거절하지 않고(거절 기준을 좁히지 않았다), 사람이 코멘트의 줄을 보고 판단한다. 줄이 그대로이거나 둘 다 없는 PR(주소만 바뀐 것)은 전처럼 ✅ 인데, 주소만 바꾸고 옛 줄을 그대로 둔 PR 은 줄이 새 사진의 것인지를 검사로 알 수 없다는 한계가 있어서 코멘트에 ℹ️ 로 '직접 확인하세요' 한 줄이 붙는다 |
| 고정 목록 대체 | 검색이 결과를 못 줄 때만 쓰이는 고정 사진 `IMAGE_POOL`(32장)에는 작가·`ixid`·사용 알림 정보가 없다. 사진마다 `GET api.unsplash.com/photos/photo-<번호>`(같은 키·머리글, 사진당 1회, 키는 리다이렉트를 따라가지 않는 머리글로만)로 조회해 `urls.raw`(ixid)·`user`·`download_location` 을 받고 같은 검사를 거쳐야 쓴다. 조회가 연달아 3번 실패하면 더 부르지 않고, 끝내 2장을 못 얻으면 지금처럼 글을 저장하지 않고 멈춘다(실패 닫힘 — 출처 없는 사진을 몰래 쓰지 않는다). 조회를 부르는 **총 횟수에도 상한**이 있다 — 한 번의 `pick_images` 호출에서 `POOL_LOOKUP_MAX_TOTAL`(6)번까지만, 성공·실패·이미지 확인(HEAD) 실패·조회가 알려 준 사진이 이미 쓴 것이었던 경우를 가리지 않고 '조회를 부른 횟수'를 세며(이미 쓴 고정 주소를 조회 없이 건너뛴 것은 세지 않는다), 닿으면 `[경고] 고정 목록 사진 조회가 한 번에 허용한 횟수에 닿아 더 시도하지 않습니다` 한 줄로 멈춘다. 처음 판에는 연속 실패만 세서 이미지 확인이 계속 실패하면 최악 32번까지 조회했다(독립 검증 ④ — 데모 앱 한도는 시간당 50회이고 Blogger 와 같은 키다) |
| 키 없음·연습 실행 | 연습 실행(DRY_RUN)+키 없음은 가짜 사진(`photo-dry…`)에 가짜 출처(`STUB_CREDIT`)를 붙여 실제와 같은 모양의 글을 만든다(아무것도 저장하지 않는다). **키 없음+실제 실행**은 고정 목록을 조회할 수 없어 저장하지 않고 멈춘다(예전에는 출처 없는 고정 사진으로 올라갔다) |

**한계**: ① 이 변경 이전의 글은 출처 줄·`ixid` 가 없는 그대로다(`_posts/` 는 고치지 않았다 — 되돌려 채우려면 작가 조회 API 호출이 필요해 운영자 결정 항목) ② 홈페이지 `index.html` 의 기본 썸네일 4장과 글 카드·모달의 대표 이미지에는 출처 표시가 없다(광고 표면이라 손대지 않았다 — 기본 썸네일을 Unsplash 가 아닌 단색 틀로 바꾸기·출처 문구 달기·그대로 두기 중 운영자 결정) ③ 고정 목록 조회 `GET /photos/photo-<번호>` 가 실제 Unsplash 에서 되는지는 확인하지 못했다(시험은 가짜 응답) — 안 되면 대체 경로는 쓰이지 않고(출처 없는 사진을 쓰지 않는다) 검색 결과가 없는 날은 글이 멈춘다 ④ Unsplash 키가 만료되거나 시간당 한도(데모 50회)를 넘으면 새 글이 예비 사진으로 대체되지 않고 멈춘다(빨강) — 예전에는 조용히 출처 없는 예비 사진으로 올라갔다 ⑤ 출처 줄은 글 본문의 이미지 아래에만 있다(레이아웃은 그대로)

**멈춘 새 글은 다음 정기 실행에서 되풀이된다(독립 검증이 짚은 한계 — 코드는 이번에 바꾸지 않았다)**: 키 만료·한도·키 없음이면 새 글이 멈추는데, 그 슬롯(9시·18시)이 열려 있는 동안 정기 실행이 열릴 때마다(`chanceblog.yml` 매시 17분·47분) 뉴스 수집과 Gemini 호출을 한 뒤 사진에서 멈추는 일이 되풀이된다. 하루 최대 약 30번(9~17시 18번 + 18~23시 12번) 헛호출이 될 수 있고, Gemini 와 같은 무료 한도를 쓴다. 실행 요약에는 '사진 문제'라는 말이 없고(`실패 — RuntimeError(로그를 보세요)`) 원인은 로그에만 있다. 워크플로 파일과 요약 코드는 광고·운영 표면이라 이번 변경에서 건드리지 않았다(T3). **운영자가 정할 일: 사진이 실패했을 때 재시도 간격을 늘릴지**(예: 사진 실패 뒤 몇 시간은 건너뛰기, 요약에 사진 실패를 따로 적기) — 정하면 따로 요청한다.

**남은 한계 — 독립 검증이 '낮음'으로 적은 것(코드 변경이 필요해 이번에 고치지 않았다)**: ① 모델이 코드 펜스나 들여쓴 코드 블록 안에 Unsplash 이미지 줄을 쓰면 그 줄 뒤에도 출처 줄이 들어간다(그런 글을 모델이 쓸 때만) ② 모델이 쓴 '정확히 같지 않은' 흉내 줄(`> ` 로 시작하는 인용·이름에 날것 HTML 이 든 줄)은 일반 글로 남아 `Photo by` 줄이 둘 보일 수 있다(설계 — 우리가 만든 줄만 지운다) ③ `ixid` 허용 문자(영숫자·`_`·`-`·`=`) 밖의 값(`+`·`/` 등)은 조용히 빠지고 로그에 `[IXID]` 줄만 남는다 — 실제 `ixid` 의 모양은 확인하지 못했다 ④ 작가 이름의 `$$…$$`(kramdown 수식 표기)는 이스케이프하지 않는다 — 사이트에 수식 도구가 없어 무해할 것으로 보지만 진짜 kramdown 은 돌려 보지 못했다 ⑤ 글을 쓰는 쪽(파이썬 3.10)과 검사하는 쪽(3.12)의 유니코드 표가 다르면 드문 글자가 든 이름의 줄 판별이 어긋날 수 있다(이론) ⑥ 고정 목록 조회 응답이 다른 호스트로 리다이렉트되면 그 응답을 믿는다(키는 따라가지 않는다), 1초에 1바이트씩 오는 응답은 전체 시간 상한이 없다(검색도 같다) ⑦ 본문 이미지 줄이 없는 기존 글 12편·홈 카드·모달·기본 썸네일에는 줄을 넣을 자리가 없다(위 ①②)

**관측이 필요한 것**(실제 Unsplash 를 한 번도 호출하지 못했다): 첫 실제 실행에서 ① 응답의 `ixid` 가 영숫자·`_-=` 모양인지(아니면 `[IXID]` 줄이 뜨고 `ixid` 없이 쓴다) ② 사진 조회 응답의 모양 ③ 글 화면에서 출처 줄이 이미지 아래 한 줄로 보이는지.

## 4-9. 제한 재개 잠금 — 사람 승인 없는 공개 경로 0개 (`pipeline/publish_lock.py`, 2026-11-09)

운영자 결정(일정·제한 재개, 2026-11-09): 발행 정지(`PIPELINE_PAUSE`)를 풀기 전에 Chance 는 승인 흐름(`publish_flow: pr`)·Blogger 는 초안 전용·자동/직접 게시 꺼짐·하루 최대 1편(재개 뒤 일주일에 1–2편 — 확인 요청 007 답, 2026-11-09)이어야 하고, 이것을 **코드와 시험으로** 보장하지 못하면 정지를 유지한다. 승인 없이 공개 화면을 바꿀 수 있는 길의 전수조사 표(P1–P6)와 각 길을 막는 방법은 [`PUBLISH_PATHS.md`](./PUBLISH_PATHS.md)가 정본이고, 여기에는 구조만 적는다.

**스위치**: 레지스트리 최상위 `resume_lock: true`(§3). **키가 없거나 `false` 면 이전과 같다**(꺼짐이 기본 — 켜는 것은 별도 T3 변경이었고 이 구현 병합 자체는 레지스트리 값을 바꾸지 않았다). 값이 `true`·`false` 가 아니면 켜진 것으로 읽고 오류다(fail closed) — 이것(L0)은 **값 오타만** 막는다. 키 이름 오타(`resume_lok`·대소문자·하이픈·뒤 공백 — 줄인 이름이 `resumelock` 을 품거나 편집 거리 2 이내)와 위치 오류(최상위 밖 어느 깊이든 — `defaults`·블로그 항목과 그 안의 `limits` 등, 깊이 상한 16)는 잠금과 무관하게 항상 적용되는 규칙 K1(최상위에는 알려진 키만)·K2(`resume_lock` 은 최상위에만)가 막고, 실행 시에도 멈춘다(오류 문장은 앞 20개와 '외 N개' 한 줄). 알려진 최상위 키는 `publish_lock.KNOWN_TOP_LEVEL_KEYS` 와 시험이 못박는다 — 새 최상위 키를 더하는 변경은 그 목록과 시험을 함께 고치고, 이 목록·K1·K2·`SHADOW_RUN` 값 집합을 바꾸는 것은 T3 다([`SECURITY_GUARDRAILS.md`](./SECURITY_GUARDRAILS.md) §3).

**켜졌을 때 코드가 강제하는 것**(모두 같은 순수 함수 `publish_lock.lock_errors` 의 규칙을 읽는다):

| 곳 | 하는 일 |
|----|---------|
| 레지스트리 검증(`validate_registry` → `python -m pipeline.registry`·`pipeline.plan`·`pipeline.run`·검증기 REG-1) | 항상(잠금과 무관): 알려진 최상위 키만(K1)·`resume_lock` 은 최상위에만(K2 — 최상위 밖 어느 깊이든 검사). 켜졌을 때 규칙 L0–L10 을 어기면 오류: `chance.publish_flow` 는 `pr`(L1·L3), Chance 밖 블로그의 `mode` 는 `off`·`draft`·`package`(L2), 하루 상한 1(L4·L7), `chance.limits.max_open_drafts` 1 이상 3 이하(L5), `chance.languages` 값(L6), `chance.limits.max_posts_per_week` 가 있고 1 이상 2 이하(L8), `chance.quality_gate` 는 `hold`(L9), `chance.content_source` 는 `facts` 이고 그때 `chance.languages` 는 `["ko"]`(L10). 별개로 `limits.max_posts_per_week` 값은 잠금과 무관하게 1–14 정수여야 한다(`registry.py` — 모든 블로그·`defaults.limits`) |
| 생성기 시작 가드(`generator.py` `main()` 정지 검사 직후 한 줄 `publish_lock.guard_start`) | 규칙 위반이면 글을 만들지 않고 `::error::`·종료 1. 기존 글 이미지 교체(main 직접 커밋)는 종료 1. 하루 상한·열린 초안 상한·주간 상한(굴러가는 7일)에 닿으면 건너뜀(종료 0 — 상한을 보는 순서는 하루 → 열린 초안 → 주간이고 원격 초안 목록은 한 번만 읽는다). 이력 파일이 깨졌거나 이력 항목의 날짜를 믿을 수 없으면(주간 상한) 상한을 셀 수 없어 멈춤. 잠금 키가 오타·잘못된 위치(K1·K2)여도 멈춘다. 잠금이 켜져 있으면 로그에 `[잠금] 제한 재개 잠금: 켜짐` 한 줄(꺼져 있으면 — 키가 없어도, `false` 여도 — 아무것도 남기지 않는다). 연습 실행·그림자 실행은 상한을 세지 않는다(가드에 닿은 규칙 위반은 여전히 멈춘다). `SHADOW_RUN` 값 집합은 켜짐 `1·true·yes·on·enabled`·꺼짐 비움·`0·false·no·off·disabled`, 그 밖의 값은 잠금이 켜져 있을 때 종료 2. 합친 뒤 `main()` 순서는 정지 검사 → 그림자 분기(GATE) → 이 가드 — 그림자 분기가 읽기 전용으로 끝나므로 그림자 실행은 가드에 닿지 않고 가드의 그림자 예외는 방어선이다 |
| `drafts.chance_flow()`(워크플로 '발행 흐름 확인' 단계·`draft_flow deliver`·생성기가 읽는 한 곳) | 규칙 위반이나 잠금 키 문제(K1·K2)면 `direct` 로도 `pr` 로도 답하지 않고 멈춘다 → 그 단계가 실패하면 뒤 단계(직접 커밋·배포 요청·초안 올리기)가 돌지 않는다. `chanceblog.yml` 은 고치지 않았다(단계 목록을 시험이 고정한다) |
| Blogger 러너(`pipeline/run.py`) | 레지스트리를 읽자마자 규칙 검사 — 위반이면 어떤 글도 만들지 않고 `::error::`·종료 2. 수동 `publish`(즉시 게시) 입력은 어떤 표기(`publish`·`on`·`1`·`true`·`yes`·`--publish on`)로도 거절. 초안함 업로드(`draft`)·파일 저장(`off`)은 그대로 된다 |
| `chance-fix-images.yml` 첫 단계(`python -m pipeline.publish_lock check-direct`) | 직접 커밋 워크플로는 잠금이 켜져 있거나 레지스트리를 읽지 못하거나 잠금 키가 잘못 적혀 있으면 멈춘다(연습 실행은 저장하지 않으므로 이 단계를 건너뛴다) |
| `chance-shadow.yml`(그림자 실행, 읽기 전용) | 체크아웃 바로 뒤 첫 단계가 `pipeline/shadow_run.py`(GATE 묶음)가 없으면 실패한다 — 그 코드가 없으면 생성기가 `SHADOW_RUN` 을 몰라 글을 만들고 한도를 쓰므로 GATE 없이 이 워크플로가 도는 것을 구조로 막는다(잠금은 GATE 보다 먼저 병합됐으므로 켜는 변경은 GATE 병합 뒤에만 한다 — [`PUBLISH_PATHS.md`](./PUBLISH_PATHS.md) §6) |

**하루 상한 1편의 단위와 이유**: 이력(`history.json`)의 한국 날짜가 오늘인 항목 수다 — 정기 실행·수동 실행(연습 제외) 모두. 잠금이 꺼져 있을 때(켜기 전)는 정기 실행이 슬롯 2개로만 하루 2편을 지키고 수동 실행은 상한을 따지지 않는다(D-54, §2-1 '수동 실행의 기본값') — 그 동작은 바뀌지 않았고 잠금이 켜져 있을 때만(지금) 코드가 강제한다. 승인 대기·닫힘·병합이 모두 이력에 남으므로 닫은 뒤에도 같은 날 다시 만들지 않는다.

**열린 초안 상한**(`chance.limits.max_open_drafts`, 값이 있고 `publish_flow` 가 `pr` 일 때 — 잠금과 무관하게 키가 있으면 적용): 생성기 프로세스에는 저장소 쓰기 토큰을 주지 않으므로(시험이 고정) GitHub API 로 열린 PR 수를 세지 못한다. 그래서 git 으로 원격의 초안 브랜치(`ai/draft/…`)를 읽고 글이 이미 main 에 있는(병합된) 초안을 뺀 수를 센다. **닫은 초안도 브랜치가 정리되기까지(7일) 센다** — 실제 열린 PR 수보다 크거나 같아 상한을 넘기는 쪽으로는 틀리지 않는다. 브랜치를 읽지 못하면 이번 실행을 건너뛴다(fail closed).

**주간 상한**(`chance.limits.max_posts_per_week`, 잠금이 켜져 있을 때만 — 운영자 조건 '재개 시 주 1–2편', 확인 요청 007 답): 굴러가는 7일(오늘을 포함해 오늘과 그 6일 전까지, KST 날짜 — 달력 주가 아니다)에 Chance 가 만든 글이 값(1 또는 2)에 닿으면 정기·수동 실행 모두 새 글을 만들지 않고 정상 건너뜀한다. 센 것은 **이력의 글(공개·승인 대기·닫힌 초안·병합된 글 모두)과 이력에 아직 없는 열린 초안 브랜치**이고 두 목록은 초안 브랜치 이름으로 이어 중복 없이 센다. 날짜를 믿을 수 없는 이력 항목(없음·YYYY-MM-DD 가 아님·오늘보다 뒤)이 있거나 원격 초안 목록을 읽지 못하면 멈춘다(fail closed). 세는 방법·창 경계·이상한 값의 처리 표는 [`PUBLISH_PATHS.md`](./PUBLISH_PATHS.md) §4-4. Chance 밖의 블로그(Blogger·네이버 초안 패키지)에는 강제하지 않는다 — 운영자가 직접 게시하는 초안 흐름이고 하루 상한(L7)이 그대로 있다.

| 코드(`[SKIP] code=…`) | 뜻 | 종료 |
|-----------------------|----|------|
| `LOCK_BLOCKED` | 잠금이 켜져 있는데 규칙 위반·이미지 교체·이력 손상·이력 날짜를 읽을 수 없음 등으로, 또는 잠금 키 오타·잘못된 위치(`rules=K1`·`K2`)로 멈춤(`rules=`·`reason=` 칸) | 1(Blogger 러너는 2, 모르는 `SHADOW_RUN` 값은 2) |
| `LOCK_DAILY_CAP` | 오늘 이미 하루 상한만큼 만들어져 건너뜀 | 0 |
| `LOCK_WEEKLY_CAP` | 최근 7일(굴러가는 창)에 이미 주간 상한만큼 만들어져 건너뜀(`since=`·`until=`·`week=`·`cap=` 칸) | 0 |
| `OPEN_DRAFTS_CAP` | 열린 초안 브랜치가 상한에 닿아 건너뜀 | 0 |
| `OPEN_DRAFTS_UNKNOWN` | 열린 초안 브랜치를 읽지 못해 건너뜀(고정 문장 `::warning::`) | 0 |

**검증**: `tests/test_publish_lock.py`(규칙·가드·생성기·러너·명령줄·워크플로 단계 조건), `tests/test_publish_lock_weekly.py`(주간 상한 — 규칙 L8·레지스트리 검증·세기·가드·생성기 하루하루·K1·K2 불변), `tests/test_publish_paths.py`(워크플로 쓰기 신호 전수표가 실제 파일과 같음·새 쓰기 길이 생기면 빨강·규칙 매트릭스·그림자 워크플로 읽기 전용). 켜는 값 목록은 [`PUBLISH_PATHS.md`](./PUBLISH_PATHS.md) §6.

## 4-10. 구조화 Fact 경로 — 외부 기사 요약 대신 구조화 데이터로 글을 만드는 길, 1단계 부품 (`pipeline/facts.py` 외, 2026-11-09)

운영자 결정(2026-11-09): 자동으로 쓰는 외부 자료는 권리·약관·상업·AI 이용이 분명한 **구조화 데이터**뿐이고, 글은 '공식 구조화 데이터 → 정규화한 Fact → 자체 계산 → 자체 비교·분석 → 자체 문장'으로 만든다(규칙 기반 초안은 AI 없이 돈다). 제한 재개 필수 16항목 중 6번의 **1단계(핵심 부품)** 이다. **1단계는 새 모듈·새 시험·문서만 있고 생성기·워크플로·레지스트리에는 연결하지 않았다** — 연결(`chance.content_source: "facts"`)은 2단계(아래 S2b)이고 켜는 것은 T3 다. 객체·계산식·참조 표시·어댑터 계약·체크리스트·이미지 문제·2단계 계획은 [`FACT_PATH.md`](./FACT_PATH.md).

| 모듈 | 역할 | 입출력 |
|------|------|--------|
| `pipeline/facts.py`·`calc.py`·`fact_topics.py`·`adapters/`(`base.py`·`mock_stats.py`)·`recipes.py`·`fact_assembler.py` | 불변 값 객체(Fact·출처 기록·계산 결과)와 `⟦F:id⟧` 참조·렌더러(숫자는 모두 Fact 에서, 보이는 소수 자리는 단위 표와 자료의 정밀도 중 큰 쪽, 계산·표시는 호출한 쪽의 decimal 전역 문맥에 기대지 않는 명시한 문맥 안에서) → 결정적 계산식 F01–F14 → 주제 허용 목록(범주별 키·라벨·단위·지역 낱말, 차단 낱말) → 구조화 응답(JSON·CSV)만 읽는 어댑터 계약과 가짜 Provider → Recipe 3개(시계열 변화·지역 비교·임계값 기록)와 규칙 기반 한국어 조립기(`assemble` — 못 맞추면 `Insufficient`, 예외 없음) | **없음**(순수 함수 — 네트워크는 주입된 `opener`, 시각은 인자, 난수 없음, 표준 라이브러리만) |

**S2a(2026-11-10)** — 첫 제공처 NOAA 우주날씨의 순수 어댑터(`pipeline/adapters/noaa_swpc.py`)·지역 없는 글 틀 R04–R06(`pipeline/recipes_noregion.py`)·후보 순서와 기간 중복 방지 키(`pipeline/fact_candidates.py`)·Fact 꼬리표·**제목에 값을 넣지 않는 정책**·출처 문구 자동 첨부 검사를 더했다(같은 표의 모듈 묶음에 속하고 연결하지 않았다 — [`FACT_PATH.md`](./FACT_PATH.md) §14).

**S2b(2026-11-11)** — 2단계의 연결 부분: 레지스트리 `chance.content_source`(`feed` 기본·`facts`)와 생성기의 Fact 분기(`generate_fact_post` — 피드·모델·사진을 부르지 않는 별도 함수)·후보 공급 함수(`pipeline/fact_supply.py` — 이력의 발행일로 차례를 정하는 `fact_candidates.select_candidates`)·허용 목록 관문과 호출 예산을 거는 연결 코드(`generator.fact_opener`)·그림자 실행의 같은 분기(`shadow_run.run_facts`)·자체 카드 이미지(`assets/fact-card.svg`)·출처 표식과 이력 칸을 이었다. **S2b 병합 시점에는 켜지는 값이 하나도 없었고**(켜는 변경은 `FACT_PATH.md` §15-8) 꺼진 상태(`content_source` 없음·`feed`)의 출력은 이전과 바이트까지 같다. 시작할 때 스위치·허용 목록 모드·레지스트리 검증·제공처 ACTIVE 와 이미지 두 가지를 못 채우면 글을 만들지 않고 결과 코드 `FACT_NOT_READY` 로 정상 종료한다. 워크플로의 AI 키 식(AF7)은 T3 워크플로 패치로 병합했다 — [`FACT_PATH.md`](./FACT_PATH.md) §15.

**연결은 한 줄이다**(S2b): `generator.py` 의 `from pipeline import fact_supply` 한 줄이 이 모듈들을 부르는 유일한 연결이고 `pipeline/` 의 다른 모듈·워크플로·다른 시험은 이 모듈들의 이름을 부르지 않는다(`tests/test_fact_structure.py` 의 '허용 연결 한 군데'). SRC(허용 목록)와는 `facts.ProviderLike`·`RegistryLike` 최소 프로토콜(덕 타이핑)로만 맞물리고 그 모듈을 import 하지 않는다 — 허용 목록 관문·호출 예산은 생성기의 연결 코드 한 곳이 감싼다.

## 4-11. AI 흐름 방어 — 구조화 Fact 글이 AI 로 새지 않게 하는 표식·방벽·정적 규칙 (2026-11-10, 방어 묶음)

운영자 확인 요청 007 의 조건 ①(AI 흐름 전수 확인)은 '지금 길은 0개, 2단계(생성기 연결)를 방어 없이 이으면 9곳이 열린다'였다. 열리는 핵심 이유는 구조화 Fact 글의 제목에 공개 자료의 값이 들어 있고, 기존 코드가 `_posts` 의 제목·태그·분류를 AI 입력으로 보내는 자리가 넷이라는 것이다(새 글의 최근 제목·이미지 교체 검색어·Blogger·Naver 재작성 사유·이슈 수정의 이미지 검색어). 그 길을 Fact 글이 한 편도 없는 지금 먼저 닫았다. **켜는 변경은 없다** — 레지스트리·워크플로·`content_source` 가 하나도 바뀌지 않고, 표식 글이 없으면 모든 흐름의 출력은 이전과 바이트까지 같다. 전체 설명과 표: [`AI_FLOW.md`](./AI_FLOW.md).

| 장치 | 역할 | 시험 |
|------|------|------|
| 출처 표식 | 글 머리말의 `provenance: "facts"` 와 이력 항목의 같은 칸. 읽는 곳은 `pipeline/provenance.py` 한 군데, 쓰는 곳은 생성기뿐(지금은 없다). 알 수 없으면 막는다 | `tests/test_provenance.py` |
| 표식 소비자 | `load_posts`·`existing_titles`·`entry_titles`·`other_blog_titles` 의 기본값이 `for_ai=True`(표식 글 제외), `diagnose`·`repair`·`op_image`·`op_llm_patch`·`pages` 가 표식 글을 AI 로 보내지 않는다 | `tests/test_ai_flow_consumers.py` |
| 런타임 방벽 | AI 입구 둘(`call_gemini_with_fallback`·`pipeline/llm.py` 의 호출 객체)이 부르기 직전 프롬프트에 표식 글의 제목·설명 글자가 있으면 `AiInputForbidden` 으로 멈춘다. 못 막는 것(뒤쪽 조각·값·의역·번역)은 시험이 '못 막는다'고 단언한다 | `tests/test_ai_guard.py` |
| 정적 규칙 | `tests/ai_flow_scan.py` 의 AF0–AF6·AF8(AF4 는 진입 함수 목록이 비어 있어 합성 시험뿐, AF7 은 2단계) — 임포트 격리·AI 호출 지점·`llm` 소비자·`_posts` 읽기 지점의 등록과 Fact 분기의 AI 0(진입 함수 목록은 2단계가 채운다) | `tests/test_ai_flow.py`·`tests/test_ai_flow_docs.py` |

**남은 일(2단계·허용 목록 묶음)**: 생성기의 Fact 분기·AI 키 미전달(AF7)·표식 쓰기 연결·`NoConnectionTest` 의 '허용 연결 한 군데' 개정·레지스트리 스키마(AI 에 쓰지 않는 제공처)와 `SOURCE_POLICY.md` 문장 정리는 이 묶음이 하지 않는다([`AI_FLOW.md`](./AI_FLOW.md) §11·§12).

## 5. 상태·멱등성·동시성

- **이력 스키마 v1**: `v`, `blog`, `date`(KST `YYYY-MM-DD`), `generated_at`(ISO, KST), `status`, `topic`, `topic_source`(`seed`·`llm`·`override`), `title`, `labels`, `url`, `post_id`, `model`, `attempts`, `reasons[]`, `image`(Blogger에서 대표 사진을 붙인 실행에만 — Unsplash 사진 ID, 이 블로그 이력의 마지막 30개 항목 안에서 같은 사진을 다시 쓰지 않는 기준, §4-7).
  `status`: `posted`(즉시 게시) · `draft_uploaded`(Blogger 초안함에 업로드 — `post_id`·`url`은 API 응답, 블로그 ID는 기록하지 않는다) · `package_issued`(티스토리·네이버 초안 패키지 이슈를 만듦 — `post_id`는 이슈 번호, `url`은 이슈 주소, 공개되지 않음) · `draft`(저장소 파일에만 저장) · `generated_unpublished`(옛 기록: 게시 시크릿이 없던 때의 초안 — 지금은 게시 대상이 시크릿이 없으면 종료 2로 멈추고 기록하지 않는다) · `rejected` · `publish_failed`(게시·업로드·인증 점검 실패 — 인증 점검 실패는 글을 만들기 전이라 `topic`이 비어 있다) · `llm_failed` · `skipped_no_topic`.
- **일일 상한**: `posted`·`draft`·`draft_uploaded`·`generated_unpublished`·`package_issued` 건수가 `max_posts_per_day`에 도달하면 건너뛴다(`rejected`·`llm_failed` 등 글이 안 나온 실행은 세지 않는다). 예외로 `publish_failed`는 **응답에서 글 ID(`post_id`)를 읽은 것만** 센다 — 올리다 실패했어도 초안·글이 이미 Blogger에 만들어졌을 수 있어, 세지 않으면 같은 날 재실행이 초안을 또 만든다. 글 ID가 없는 실패(인증·네트워크 등)는 세지 않는다. 이 이유는 `DAILY_CAP` 주석과 요약에 적히고, 운영자는 Blogger 초안함·글 목록을 확인한다(`topic` 입력은 상한을 건너뛴다). 워치독은 `posted`·`draft_uploaded`·`package_issued`를 '글이 나온 날'로 센다(`pipeline/health.py` 의 `REAL_POST_STATUSES`. 실행 요약의 점검 결과 표(마지막 글·최근 7일 글 수)도 같은 집합을 쓰고, 초안 패키지 채널은 그 칸에 `(초안 이슈)`가 붙는다 — D-86).
- **쿨다운**: 프로필 `topic_cooldown_days` 안에 같은 주제(유사도 0.8 이상)는 다시 쓰지 않는다.
- **교차 중복**: 다른 블로그의 이력 제목과 유사도 `other_blogs`(0.6) 이상이면 주제·제목 모두 탈락. (Chance 이력은 문자열·객체 혼합이라 `state.entry_titles`가 모두 처리한다.) **글자 유사도라 같은 언어 안에서만 걸린다** — 영문 글을 번역한 한글 제목은 유사도가 대체로 0.2 이하(독립 검증 측정 0.12~0.18)라 통과하므로 영·한 번역·복제는 코드가 못 잡고 운영자가 눈으로 확인한다(§7-1 '한글 AI·도구 프로필').
- **멱등 게시**: 게시 재시도 전에 같은 제목 글이 방금 올라갔는지 확인한다(응답만 실패한 경우의 중복 방지). 초안 패키지는 이슈 본문 첫 줄의 숨은 표지(`<!-- draft-id: <블로그키>-<날짜>-<해시> -->`)로 같은 초안의 이슈(열림·닫힘 모두)를 찾아 중복을 막는다(같은 글을 다시 올리려는 재시도만 막는다 — 표지의 해시가 제목·본문에서 만들어지므로 이력 파일이 사라진 날 다른 글이 만들어지면 이슈가 또 생긴다. 하루 상한은 이력 파일이 지킨다).
- **원자적 쓰기**: 임시 파일에 쓰고 교체한다. 손상된 이력은 읽지 못하면 실행을 멈춘다.
- **동시성**: 블로그마다 `concurrency: blogger-<key>`(공용 워크플로 안의 `generate` 잡, 초안 패키지는 `tistory-<key>`·`naver-<key>`), 매트릭스는 `max-parallel: 1`, push는 `pull --rebase` 후 최대 3회 재시도. Blogger 래퍼는 그 위에 **워크플로 단위 줄**(`blogger-en`·`blogger-ko`, `cancel-in-progress: false`)을 따로 둔다 — 안쪽 줄 `blogger-<블로그 key>`와 이름이 같으면 부르는 쪽과 불린 잡이 서로를 기다려 멈추므로 같은 이름을(GitHub 처럼 대소문자만 달라도 같은 이름이다) 쓰면 REG-6이 오류로 막는다.
- **시간**: 내부는 UTC aware, 날짜 경계는 KST, cron은 UTC.

## 6. 시크릿 전달 방식

레지스트리에는 역할별 **Secrets 이름**만 있다. Blogger 는 채널별 래퍼 워크플로(`blogger-en.yml`·`blogger-ko.yml`)가 `secrets:` 에 **그 블로그의 시크릿 이름을 하나씩 짚어**(`PIPELINE_SECRET_BLOG_ID` 항목에 `secrets.BLOGGER_BLOG_ID` 표현식을 넣는 식으로) 역할 이름 `PIPELINE_SECRET_<ROLE>` 으로 공용 워크플로(`blogger.yml`)에 넘기고, 공용 워크플로가 러너 단계의 환경변수로 그대로 넘기면 러너가 그 값을 쓴다(`registry.resolve_secrets`). `secrets: inherit` 는 쓰지 않는다(모든 시크릿이 이름 없이 넘어가 WF-13 이 오류로 막는다). 영문 래퍼는 `BLOGGER_*` 4종, 한글 래퍼는 `BLOGGER_KO_*` 4종만 넘기고 `GEMINI_API_KEY`와 선택 시크릿 `UNSPLASH_ACCESS_KEY`(대표 사진용, §4-7)만 공유한다 — 두 블로그가 계정·OAuth 클라이언트를 나누는 이 구조가 레지스트리 시크릿 이름과 래퍼 매핑이 어긋나면 깨지므로 검증기 REG-6이 둘을 대조한다. 로컬 수동 실행은 레지스트리에 적힌 이름(`BLOGGER_BLOG_ID`·`BLOGGER_KO_BLOG_ID` 등)을 그대로 읽는다. 새 Blogger 블로그는 새 채널이라 새 래퍼가 필요하다(§7-A) — 시크릿 이름은 래퍼와 레지스트리 두 곳에 같게 적는다.

텔레그램 알림용 시크릿 `TELEGRAM_BOT_TOKEN`·`TELEGRAM_CHAT_ID`는 블로그 시크릿이 아니라 저장소 공통 값이라 레지스트리를 거치지 않는다. 워크플로가 알림을 부르는 단계(`chanceblog.yml`의 알림 단계·`blogger.yml`의 러너 단계(부르는 래퍼가 `secrets:`로 같은 이름으로 넘긴 값)·`ops-inbox.yml`·`telegram-test.yml`)의 `env`에 같은 이름으로 넘기고 (그 밖의 자리에 쓰면 검증기 WF-13 이 오류), `pipeline/notify.py`가 환경변수에서만 읽는다(§4-5). 시크릿이 없으면 알림은 꺼져 있고 다른 동작은 바뀌지 않는다.

**시크릿 값의 보이지 않는 문자**(2026-10-28, 결함 D-79, 이슈 #58): 채팅 앱·문서에서 복사해 붙여넣은 값에는 폭 없는 공백(U+200B)·단어 결합자(U+2060)·BOM(U+FEFF) 같은 글자가 섞이기 쉽고, `str.strip()` 은 이를 못 지워 인증이 이유를 알려 주지 않고 어긋났다. 그래서 값은 `pipeline/console.py` 의 `clean_secret`(보이지 않는 문자 목록·제어 문자·서식 문자를 어디에 있든 지우고 앞뒤 공백을 자름)을 거쳐 쓴다 — `registry.resolve_secrets`(Blogger·초안 패키지 러너의 Gemini 키·블로그 시크릿 전부)와 텔레그램 `Notifier`(토큰·채팅 ID)가 같은 함수를 쓴다. 지운 시크릿이 있으면 러너가 **이름만**(`registry.cleaned_secret_names`, 레지스트리에 적힌 GitHub 시크릿 이름) `::notice::` 한 줄과 인증 점검(`AUTH_CHECK_OK`·`AUTH_CHECK_FAILED`) 실행 요약에 남기고 '원본에서 바로 복사해 다시 등록하라'고 권한다(값·길이는 어디에도 쓰지 않는다). 보이지 않는 문자가 없는 값은 예전과 똑같이 앞뒤 공백만 자른 값이라 출력이 바뀌지 않는다. **범위 밖(열린 문제)**: Chance 엔진(`generator.py`)과 이슈 수정(`pipeline/edits`)은 `GEMINI_API_KEY`·`UNSPLASH_ACCESS_KEY` 를 환경변수에서 직접 읽어 이 함수를 쓰지 않는다.

**고침: Chance 엔진의 Unsplash 키 읽기**(2026-11-22, 결함 D-370, 확인 015 의 AP6 F072): 위 '열린 문제' 가운데 `generator.py` 의 `UNSPLASH_ACCESS_KEY` 읽기는 이제 `clean_secret` 을 거친다(`UNSPLASH_KEY = clean_secret(os.environ.get("UNSPLASH_ACCESS_KEY"))`, 가져올 때 한 번). 전에는 시크릿 끝에 줄바꿈이 붙으면 요청 머리글을 만드는 순간 `ValueError: Invalid header value b'Client-ID <키>…'` 가 났고 생성기가 그 문구를 키 글자째 로그에 찍었으며(`search_unsplash`·`fetch_pool_photo` 의 실패 문구), 폭 없는 공백이 섞이면 이유 없이 실패했고, 공백뿐인 값은 스텁이 아니어서 요청이 나갔다. 깨끗한 키는 예전과 바이트까지 같고, 정리하고 비면(공백·보이지 않는 글자뿐이거나 변수가 없으면) `STUB_UNSPLASH` 가 켜진다. 이슈 수정(`pipeline/edits/runner.py`)의 이미지 변경은 키가 '있는지'만 보고 `generator` 를 가져오므로 같은 정리를 받는다. **아직 열린 문제(D-371·D-372)**: Gemini 키는 여전히 `clean_secret` 없이 읽고(`generator.py` 의 `GEMINI_API_KEY` 는 그대로, `pipeline/edits/runner.py` 는 `.strip()` 만 한다), 생성기의 `_scrub` 는 Gemini 키만 글자 그대로 가린다 — 승인(확인 015)이 Unsplash 읽기에만 있어 건드리지 않았다. 눈에 보이는 라틴-1 밖 글자(한글 등)가 낀 키는 지금도 요청 머리글에서 `UnicodeEncodeError` 로 멈추지만 그 문구에는 글자 하나와 위치만 있다. 시험: `tests/test_generator_unsplash_key.py`.

## 7. 블로그 추가 플레이북

### A. 같은 플랫폼(Blogger) 블로그 추가 — 채널 워크플로 필요(`channel` 규칙, §3)

채널(`channel.label`)은 블로그마다 달라야 하고 그 블로그 워크플로의 `name` 접두사와 같아야 하므로, **Blogger 블로그를 하나 더하면 채널 래퍼 워크플로도 하나 더한다.** `blogger.yml`은 2026-10-27에 재사용 워크플로(`on: workflow_call`, `[내부] Blogger 글 작성 공용(직접 실행하지 마세요)`)가 됐고, 채널마다 얇은 래퍼(`blogger-en.yml` = `[Blogger 영문]`, `blogger-ko.yml` = `[Blogger 한글]`)가 자기 cron·수동 입력·동시 실행 줄·시크릿 이름을 갖고 `blog: <레지스트리 key>`를 `with:`로 넘겨 공용 워크플로를 부른다. 새 블로그는 가장 가까운 래퍼를 복사해 이름의 라벨·run-name·cron·`with.blog`·동시 실행 줄 이름·`secrets:` 의 시크릿 이름을 바꾸고 `registry.CHANNEL_LABELS`에 라벨을 더한다. 래퍼가 레지스트리와 맞는지는 검증기 **REG-6**(§3)이 PR 단계에서 확인한다 — `with.blog`·다섯 입력의 명시·넘기는 시크릿 이름, 호출 잡의 `permissions` 가 **정확히 `contents: write` 하나**(`id-token`·`issues` 같은 추가 권한은 오류), 동시 실행 줄 이름이 래퍼끼리·공용 워크플로 안의 줄과 다름(GitHub 처럼 **대소문자 무시**). 정기 실행에는 `github.event.inputs` 가 없어 문자열 입력 `topic` 이 null 이 되므로 래퍼는 `with.topic` 에 표현식 `github.event.inputs.topic || ''` 를 넣어 빈 문자열을 직접 넘긴다(문자열 입력에 null 을 넘길 때의 동작이 GitHub 문서에 없다). 한글 Blogger(`blogger_kcyoon`)가 이 절차의 첫 사례다.

| # | 누가 | 할 일 |
|---|------|-------|
| 1 | 사용자 | Blogger 블로그 생성, 블로그 ID 확인, Google OAuth 클라이언트 준비(**동의 화면 "프로덕션"** — 테스트 상태는 7일 후 토큰 만료, D-11), refresh token 발급 |
| 2 | 사용자 | GitHub Secrets 등록: 블로그 전용 이름 4종(예: 한글 Blogger 는 `BLOGGER_KO_BLOG_ID`, `BLOGGER_KO_CLIENT_ID`, `BLOGGER_KO_CLIENT_SECRET`, `BLOGGER_KO_REFRESH_TOKEN`). **구글 계정·Cloud 프로젝트·OAuth 클라이언트도 다른 블로그와 따로** 만든다. LLM 키는 `GEMINI_API_KEY` 공유 |
| 3 | AI (T3 승인 후) | `blogs.json`에 항목 추가: **`mode`를 항목에 직접 적는다**(예: `"draft"`. 적지 않으면 검증기 `REG-1` 오류 — `defaults.mode`를 물려받은 새 블로그가 의도하지 않은 모드로, 예를 들어 기본값이 `auto`일 때 시크릿 등록만으로 바로 자동 게시되는 일을 막는다), 고유 `key`, **`channel`**(채널 라벨 — 그 블로그 워크플로 `name`의 `[라벨]` 접두사와 같은 글자, §3), `secrets` 이름, `state`(전용 history·content_dir), 프로필·프롬프트, **`ads`는 적지 않거나 `off`**(신규 채널은 품질 게이트를 통과하기 전까지 광고 없이 시작한다, §3 '광고 선언') |
| 3-1 | AI (T3 승인 후) | **채널 래퍼 워크플로**를 더한다(위 설명). 새 채널 라벨은 `registry.CHANNEL_LABELS`에도 넣고, `schedule.cron`은 래퍼의 cron 과 같게 적는다(REG-2). 시험이 래퍼를 이름으로 알고 있으므로(`tests/blogger_workflow_helpers.py`의 `WRAPPERS`·`WRAPPER_LABELS`) 새 래퍼를 더하면 거기에도 한 줄을 더해야 이벤트·입력 조합 대조와 시크릿 분리 시험이 새 래퍼까지 본다 — REG-6 은 래퍼의 구조(블로그 key·시크릿 이름·권한·동시 실행 줄)만 보고 `with` 식의 의미는 보지 않는다 |
| 4 | AI | `python -m pipeline.registry` · `python scripts/validate_repo.py` · `python -m unittest discover -s tests` · `actionlint` |
| 5 | AI/사용자 | Actions → 그 블로그의 래퍼(예: `[Blogger 한글] 글 자동 작성`) → Run workflow(`인증 점검만 실행`으로 먼저 인증을 확인한 뒤, `연습 실행` 체크 해제, `publish=draft`)로 Blogger 초안함에서 글 확인(체크를 풀면 실제 Gemini로 초안을 만들어 저장소에 커밋한다. 시크릿을 등록하기 전이면 `publish=off`로 저장소 초안만) |
| 6 | 워치독 | `draft` 상태로 3일 이상 운영하며 `rejected`·실패 이슈가 없는지 본다 (카나리) |
| 7 | 사용자 | `mode: "auto"` 전환 승인(T3) |

블로그 언어가 기존 프로필과 다르면(예: 영문) 3단계의 프로필·프롬프트·스텁을 §7-1의 체크리스트로 새로 만든다. 글 언어 검사·주제 가드레일 목록·시드·시험이 언어마다 필요하다. 블로그의 `languages`에 프로필의 `language`가 없으면 검증기가 오류로 막는다(D-32 재발 방지).

### B. 새 플랫폼(WordPress, Medium, 다른 Jekyll 저장소 등) — 게시 어댑터가 있는 채널

1. **정책 확인(T3)**: 해당 플랫폼 약관이 자동 게시를 허용하는지, 계정·API 방식이 무엇인지 사용자와 확정한다. **공식 자동 게시 수단이 없으면 어댑터를 만들지 않고 §7-B-2의 초안 패키지로 간다**(티스토리·네이버가 그렇다).
2. `registry.PLATFORMS`에 필수 시크릿 역할을 등록한다.
3. `pipeline/publishers/<platform>.py`에 어댑터를 만든다. 계약: `healthcheck()`, `publish(title, html, labels, draft)`, 인증 실패와 API 오류의 `PublishError(code)` 구분, **재시도 전 중복 확인**, 오류 메시지 시크릿 마스킹, `service_factory` 주입으로 가짜 서비스 테스트.
4. `pipeline/run.py`의 플랫폼 분기를 확장한다(지금은 `blogger`(게시 어댑터)와 `tistory`·`naver`(초안 패키지, `default_publisher_factory`)가 있다 — Phase 2에서 어댑터 레지스트리로 일반화).
5. 이후 A의 3~7단계.

### B-2. 공식 자동 게시 수단이 없는 채널 — 초안 패키지(티스토리·네이버, 2026-10-27 운영자 승인 D4·D7, T3)

> **상태(2026-11-03, 운영자 결정 — 채팅):** **네이버는 잠정 중단**(레지스트리 `naver_life_tips` 를 `mode: off` 로 — 정기 실행은 "대상 0개"로 초록이고 초안 이슈를 만들지 않으며, 데스크톱 이관을 마친 시점부터 데스크톱에서 발행한다. 되돌리려면 mode 를 `package` 로). **티스토리는 접근성 문제로 최종 중단**(`tistory.yml` 의 정기 실행을 껐고 수동 실행만 남는다. 레지스트리에는 2026-10-30 부터 티스토리 블로그가 없다). 아래 설명 중 "정기 실행이 하루 1편을 만든다"류는 중단 전의 모습이고, 플랫폼 코드·시험·워크플로 파일은 남겨 둔다(삭제는 운영자가 따로 원할 때).

**왜 어댑터가 아니라 패키지인가**(2026-10-27 확인, 근거: [`docs/analysis/2026-10-27_channel-management-plan.md`](./analysis/2026-10-27_channel-management-plan.md) §5-1·§11):

| | 티스토리 | 네이버 블로그 |
|---|---|---|
| 자동 게시 수단 | 없음. 오픈 API는 2024-02 종료(공지 2664). 약관·운영정책에 자동화·AI 생성물 조항은 없고 동일 내용 반복·스팸성 게시물 금지 같은 일반 조항만 있다 | 공식 글쓰기 API 2020 종료. 허락 없는 자동 게재는 약관상 금지(`docs/REQUEST_BRIEFING.md`) |
| 에디터 | PC 웹 에디터 3모드(기본·마크다운·HTML), 모드를 바꾸면 서식이 달라질 수 있다는 공식 경고. **모바일 앱 에디터에는 HTML 블록이 없다** → HTML 붙여넣기는 PC 웹 필요 | 스마트에디터. HTML 직접 입력 모드는 없다고 알고 있으나 **미확인**, 서식 있는 글을 붙여넣을 때의 서식 보존도 **미확인** |
| 이미지 | 업로드 개당 20MB. **외부 URL `<img>`는 본문에는 보이나 목록 썸네일에는 안 나온다**(공식 FAQ 39670) → 대표 이미지 1장은 직접 업로드 | 미확인 |
| 정책 신호 | 공지 2705(2026-10-12): 크리에이터 선정에서 아쉬운 사례로 'AI가 쓴 글을 거의 그대로 발행해 경험·생각이 드러나지 않는 글'(적용 2027-01-02, 발행 자체에는 영향 없다고 밝힘) | — |
| 설계 | **초안 패키지 + 운영자 복사 발행**. 로그인·세션 자동화는 만들지 않는다 | 같음. 글감은 Chance 글의 한국어 각색이 아니라 **자체 주제**(원고 변형 복제 금지, D7) |

**무엇을 만들었나**

- 레지스트리: `mode: package`, `platform: tistory`·`naver`(필수 시크릿은 `llm_api_key` 뿐), 금지 시크릿 검증(§3). **실제 `pipeline/blogs.json`에는 네이버 항목이 있다**(`naver_life_tips`, mode `package`, 운영자가 2026-10-29 R-024 에서 주소와 켜기를 승인). 티스토리 항목은 없다(2026-10-30 운영자 결정: 제외·격리).
- 러너: `pipeline/run.py`의 `delivery == "package"` 경로(기존 Blogger 경로는 바꾸지 않았다 — `tests/`와 바이트 비교로 증명, WORKLOG). 프로필·게이트·주제 선정·하루 상한·이력 규약은 그대로 재사용하고 이력 상태 `package_issued`를 더했다.
- 어댑터: `pipeline/publishers/issue_package.py` — `build_issue()`(순수 함수: 제목·본문·라벨·초안 번호)와 `IssuePackagePublisher`(GitHub REST, urllib, 의존성 추가 없음).
- 워크플로 2개: `tistory.yml`(`[티스토리] 초안 패키지 만들기`)·`naver.yml`(`[네이버] 초안 패키지 만들기`). 권한은 `contents: write`(이력)·`issues: write`뿐이고 시크릿은 Gemini 키뿐이다.

**이슈 한 개의 모양**(제목 `[초안][<채널>] <글 제목 60자>`, 라벨 `초안`·`채널:<라벨>`, 본문 맨 위 숨은 표지 `draft-id`): ① 복사용 제목(코드 상자) ② 본문 — 티스토리: HTML 모드에 붙여넣을 순수 HTML(코드 상자, `h2~h4`·`p`·`ul`·`ol`·`strong`·`em`·`br`·`blockquote`만 — 스타일·스크립트·iframe 없음) / 네이버: 이슈 화면에서 선택·복사할 서식 있는 글(렌더링되는 마크다운)과 평문 상자 ③ 해시태그(쉼표 구분, `#` 없음, 코드 상자) ④ 이미지 표(번호·용도·주소·출처·라이선스·**AI 생성 이미지 여부**, Unsplash는 작가·Unsplash 링크 표기 문구) ⑤ 근거 출처 ⑥ 게이트 점검 결과(**사실 확인은 하지 않았다**고 적는다) ⑦ 발행 체크리스트(8항목: 제목 붙여넣기 · HTML 모드 본문 · 대표 이미지 업로드 · 카테고리·홈주제 · 태그 · **직접 경험·판단 문단을 더했다** · 광고·협찬 표기 · 발행 후 주소 기록하고 이슈 닫기). 닫으면 '발행 완료', 쓰지 않을 초안은 라벨 `폐기`를 붙이거나 닫는다. 현재 자동으로 채워지는 이미지·출처는 없고(생성 파이프라인에 그 단계가 없다) 어댑터가 받을 자리와 표만 있다.

**AI 출력은 신뢰하지 않는다**(G-L9): 이슈 본문·제목이 되기 전에 `@멘션`·`#123`·`GH-123`·HTML 주석 시작(`<!--`) 뒤에 영(0)폭 공백을 넣어 알림·자동 링크·숨은 표지 위조가 되지 않게 하고(코드 상자 안도 같다. 주소·이메일 안의 것은 그대로), 복사 상자는 본문 안의 가장 긴 백틱 줄보다 한 칸 더 긴 펜스로 감싸 빠져나오지 못하게 하며, HTML 은 `gates.sanitize_html`을 한 번 더 거친 뒤 제어 문자(NUL·ESC)와 글자 방향 서식 문자(U+202E 등)를 지우고(영폭 공백은 남긴다) 네이버 마크다운은 `< > & [ ] | $ \` 같은 문법 문자를 모두 이스케이프한다. 제목 접두사·라벨은 고정값, 길이는 이슈 한도 안(넘으면 잘라 올리지 않고 `too_long`으로 실패). 이슈를 셸로 넘기지 않고 파이썬에서 API로만 쓴다.

**공개 저장소라는 점**: 이 저장소는 공개라 초안 이슈도 공개 페이지(검색 색인 가능)다 — 운영자가 블로그에 올리기 전에 같은 글이 먼저 공개되는 셈이다(승인된 D4, 공개 저장소에서 볼 수 있는 `_blogger_drafts/` 저장소 사본과 같은 수준의 노출). 이슈 본문의 주소(URL)는 소독하지 않는다(주소 안의 `@`·`#`은 링크의 일부 — AI 가 GitHub 이슈 주소를 쓰면 GitHub 이 그 이슈에 역링크를 만들 수 있다, 미확인).

**멱등·적체**: 같은 초안 번호의 이슈가 이미 있으면(열림·닫힘 모두) 새로 만들지 않는다. 이슈 만들기 요청은 한 번만 보내며 만들어졌는지 모호하면 다시 만들지 않고 멈춘다(§4-1). 같은 채널에 열린 `초안` 이슈가 3건 이상이면 새로 만들지 않는다(`PACKAGE_BACKLOG`; 라벨 `폐기`가 붙은 것은 세지 않는다 — 폐기 = 라벨 `폐기` 또는 닫기, `[운영] 확인 필요 모음`의 초안 현황판과 같은 규칙). 라벨은 없으면 만든다(색·설명 고정). 건너뛴 실행은 이력·초안 사본·커밋을 남기지 않으므로(종료 0), 운영자가 초안을 발행·정리하지 않은 채 마지막 `package_issued` 로부터 `max_gap_hours`(레지스트리 기본 48시간)가 지나면 워치독 `STALE`(심각)이 울린다(§4-2) — 문구가 원인 후보와 푸는 법을 알려 준다(D-86). 확인 필요 모음의 '블로그별 현황'은 공개된 글이 없고 초안 패키지만 있으면 '마지막 글 없음' 대신 '마지막 초안' 시각을 보여 준다.

**하지 않는 것**: 티스토리·네이버 로그인·글쓰기·세션·쿠키 자동화, 계정 정보의 저장·처리, 블로그·계정 자동 개설, 채널 간 상호 링크, 원고 변형 복제. 신규 채널은 품질 게이트를 통과하기 전까지 광고 없이 시작한다(G-C10).

**블로그 주소·주제를 받으면 해야 할 일 체크리스트**(2026-10-29 주소를 받아 1~4번과 3-1·3-2 를 했다 — 5~7번은 병합 뒤 운영자 확인, 8번은 워치독)

| # | 누가 | 할 일 |
|---|------|-------|
| 1 | 사용자 | 블로그 개설과 **주소·주제·카테고리 이름** 결정(네이버는 자체 주제 — Chance 글 각색 아님). 새 시크릿은 없다(Gemini 키 `GEMINI_API_KEY` 공유) |
| 2 | AI (T3 승인 후) | 프로필 `pipeline/profiles/<이름>.json`(한국어 Blogger 프로필 구조를 따라: 길이·제목·라벨 한도, 금지 패턴·주제 가드레일, `allow_links`, 시드 주제, `topic_expand_prompt`, AI 사용 고지 `disclosure_html`, 지어낸 경험·제품 광고 어조 금지 `prompt_extra`)과 프롬프트 파일(```text 블록과 `{topic}`) |
| 3 | AI | `blogs.json` 항목 추가: `key`, `name`, `channel`(`티스토리` 또는 `네이버`), `platform`, `url`(https), **`mode`**(T3 승인 뒤 `"package"` — 공개되지 않는 모드라 이 값으로 시작해도 사이트·블로그에는 아무 일도 없다. 승인 전에 항목만 넣어 두려면 `"off"`, 그동안 대상 0개), `workflow`(`.github/workflows/tistory.yml`·`naver.yml`), `entrypoint: pipeline/run.py`, `prompt`, `profile`, `state`(전용 history·content_dir), `schedule.cron`(워크플로와 같게: 티스토리 `20 5 * * *`, 네이버 `20 6 * * *`), `limits.max_posts_per_day`, `secrets: {"llm_api_key": "GEMINI_API_KEY"}`, `ads: "off"` |
| 3-1 | AI | 새 package 블로그를 넣는 PR에서 **걸림돌 시험을 함께 고친다**(2026-10-29 첫 실제 항목에서 했다): 실제 레지스트리의 package 블로그를 못 박은 `tests/test_package_registry.py`의 `test_the_real_registry_has_exactly_the_naver_package_blog`(옛 이름 `test_the_real_registry_has_no_package_blog_yet` — 블로그가 더 늘면 이 시험의 기대 표 `REAL_PACKAGE_BLOGS` 도 고친다), 실제 레지스트리의 키 목록·`mode`를 고정한 `tests/test_registry.py`·`tests/test_plan_and_watchdog.py`·`tests/test_auth_check_only.py`·`tests/test_batch2_integration.py`의 `test_the_real_registry_is_unchanged_by_the_merge`, 확인 필요 모음 표의 줄 수를 못 박은 `tests/test_ops_inbox_drafts.py`의 `test_the_real_registry_gives_chance_blogger_and_package_rows_with_nothing_pending`을 새 키·`mode`에 맞춘다. 임시 저장소를 실제 레지스트리 사본으로 만드는 공용 도우미 `tests/test_run.py`의 `make_root` 는 package 블로그를 사본에서 뺀다(파일을 안 옮긴 임시 저장소에서 레지스트리 검증이 깨지지 않게) — 블로그를 하나 더 하는 PR이면 늘 이 시험들이 걸린다 |
| 3-2 | AI (**T3 승인**) | 새 블로그의 이력 파일(`state.history`, 루트의 `*.json`)을 `_config.yml`의 `exclude`에 더한다. Jekyll은 밑줄로 시작하지 않는 루트 파일을 사이트에 그대로 내므로(기존 `history.json`·`blogger_history.json`이 `exclude`에 있는 이유와 같다) 안 넣으면 이력이 공개 주소가 된다. `_config.yml`은 광고 표면이라 T3 승인이 필요하고, 봇 커밋은 시험을 돌리지 않으므로(`tests/test_site_cleanup.py`가 새 루트 파일을 잡는 것은 다음 PR부터) 항목을 넣는 PR에서 미리 더한다. 저장소 초안 사본 폴더(`content_dir`)는 밑줄로 시작하는 이름(`_tistory_drafts` 등)으로 정해 사이트에 내보내지 않게 한다 |
| 4 | AI | `python -m pipeline.registry` · `python scripts/validate_repo.py` · 전체 시험. 프로필 시험(시드 전부 가드레일 통과, 정상·위험 문장 표본) |
| 5 | 사용자 | 병합 직후, 첫 정기 실행(티스토리 14:20·네이버 15:20 KST) 전에: Actions → `[티스토리] 초안 패키지 만들기`(또는 `[네이버] …`) → Run workflow(`연습 실행` 체크 유지) → 실행 요약의 이슈 본문 미리보기 확인(`mode: off`인 동안은 정지라 연습도 대상 0개). 정기 실행이 먼저 돌아도 첫 초안 이슈가 만들어질 뿐 공개되는 것은 없다 |
| 6 | 사용자 | **비공개 시험 글 1건**으로 확인: 태그 입력 방식·HTML 붙여넣기 뒤 서식·대표 이미지 업로드(회사 PC에서 파일 업로드가 되는지)·예약 발행 화면 |
| 7 | 사용자 | 첫 실제 초안 이슈(정기 실행 또는 `연습 실행`을 푼 수동 실행)를 열어 복사 상자·표·체크리스트가 보이고 위 시험 글에 붙여넣을 수 있는지 확인. 항목을 `off`로 넣어 두었다면 먼저 `mode`를 `package`로 바꾸는 T3 승인과 한 줄 수정이 필요하다 |
| 8 | 워치독 | 3일 이상 운영하며 실패·방치 이슈가 없는지 본다 |

### C. 또 하나의 Jekyll(git) 블로그

`jekyll-git` 어댑터와 공용 엔진이 필요하다(Phase 3). 그 전에는 `generator.py`를 복사하지 않는다.

## 7-1. 프로필(콘텐츠 정책)과 주제 가드레일

블로그마다 프로필 하나(`pipeline/profiles/<이름>.json`)가 "무엇을 어떤 기준으로 게시하는가"를 정한다. 레지스트리의 `profile`이 가리키고, 정규식은 Python `re`로 **대소문자를 무시**해 검사한다. 같은 성격의 블로그는 프로필을 재사용하고, 언어가 다르면 같은 구조의 프로필을 새로 만든다. 지금은 영문 `blogger_practical_en`(macat0722, 모드 draft), 한국어 `blogger_practical_ko`(쓰는 블로그가 없다), 한글 AI·도구 프로필 `blogger_ai_tools_ko`(kcyoon, 모드 draft — 아래 별도 절)가 있다.

### 프로필 필드

| 필드 | 뜻 | 한국어 | 영어 |
|------|----|--------|------|
| `language` | 글 언어 검사(`LANG`)의 종류. `ko`·`en`만 허용하고 그 밖의 값은 레지스트리가 오류로 막는다(모르는 언어는 검사가 조용히 꺼지므로) | `ko` | `en` |
| `min_hangul_ratio` / `min_latin_ratio` | `ko`: 본문 글자 중 한글 비율 하한(기본 0.5). `en`: 글자(숫자·기호 제외) 중 라틴 문자(é·ñ 포함) 비율 하한(기본 0.9). 영어는 **제목에 라틴 문자가 아닌 글자가 하나라도 있으면** 탈락한다 | 0.5 | 0.9 |
| `length` · `title` · `labels` | 본문 글자 수, 제목 글자 수, 라벨 개수·글자 수 | 900~3200 · 8~60 · 1~5개 20자 | 2400~7500 · 15~70 · 1~5개 30자 |
| `structure` · `similarity` · `topic_cooldown_days` · `max_attempts` · `allow_links` | 소제목 3개 이상·목록 필수, 같은 블로그 0.72·다른 블로그 0.6 제목 유사도, 쿨다운 60일, 재작성 3회, 링크 제거 | 같음 | 같음 |
| `prompt_extra` | 프롬프트 뒤에 붙는 추가 규칙(문자열 배열). 쓰지 말 것에 다이어트·간 건강도 들어 있다 | 한국어 4줄 | 영어 5줄 |
| `topic_expand_prompt` | 시드를 다 쓴 뒤 LLM에 새 주제를 청하는 지시문(`{n}`·`{min}`·`{max}`·`{avoid}` 자리표시자, `{n}`·`{avoid}` 필수). **없으면 코드(`pipeline/topics.py`)의 한국어 지시문** — 새 언어를 코드 수정 없이 붙이기 위한 필드 | 없음 | 있음 |
| `banned_patterns` | 효능·안전 **단정**(완치·기적·부작용 없음·100% 효과·병원 갈 필요 없음·약을 끊어라 등). 제목+본문 전체에 예외 없이 건다 → `BANNED` | 10개 | 13개 |
| `title_banned_patterns` | 클릭 미끼 제목(충격·비밀·의사들이·`!!` 등) → `TITLE_BANNED` | 11개 | 12개 |
| `leak_patterns` | AI 자기 언급·코드 펜스·템플릿 잔재·머리표 잔여물 → `LEAK` | 12개 | 16개 |
| `banned_topic_patterns` | **주제 가드레일의 위험 어휘**: 주제 후보·생성된 제목·생성된 라벨에 예외 없이 건다 → (주제는 버림) · `TITLE_TOPIC` · `LABELS`. 수동 `topic`도 같은 목록을 거친다(`TOPIC_BLOCKED`) | 56개 | 67개 |
| `body_banned_patterns` · `body_safe_patterns` | (선택) 생성된 본문의 위험 표현과, 있어도 건너뛸 전문가 상담·면책 **절** → `BODY_TOPIC`. 없으면 본문 위험 낱말 검사를 하지 않는다 | 56개 · 4개 | 57개 · 4개 |
| `body_clause_split_patterns` | (선택) 문장을 절로 쪼개는 접속어·연결 어미(영어 `, but`·`, so`·`, though`·`, and`+새 절, 연결어 앞뒤의 쉼표가 있든 없든 `so`·`or`·`because`·`unless you`·`however` 등 + (도입구가 끼어도) 상담 구절, 한국어 `~지만`·`~하되`·`~는데`·`~서`·`그러므로`·`그렇기 때문에`…). `;` `:` `—` `--`와 띄어 쓴 하이픈은 모든 언어에 공통이라 코드에 있다. 상담 구절이 없는 절은 면제되지 않는다. 패턴마다 따로 컴파일한다(`(?i)`·같은 이름의 묶음도 된다) | 6개 | 7개 |
| `body_safe_veto_patterns` | (선택) 상담·면책 구절이 있어도 **면제하지 않는** 표현 — 용량(`400 mg`·`400mgs`·`100 ug`·`0.4 g`·`10,000 units`·`2 capsules`·`2 softgels`·`3 gummies`·`a 400-mg tablet`·`four hundred milligrams`, 한국어 `밀리그램`·`2알`·`반 알`·`두 캡슐`). 단위 `g`는 대소문자를 구분해 `5G`(통신)는 용량이 아니다 | 2개 | 2개 |
| `disclosure_html` | AI 사용·면책 문구. 게이트를 통과한 **뒤** 게시 직전에 붙인다(`append_disclosure`) | 한국어 | 영어(AI 도움·일반 참고용·진단/치료 대체 아님·전문가 상담) |
| `seed_topics` | 시드 주제(8~60자). 모두 `banned_topic_patterns`를 통과해야 한다(레지스트리 검증) | 32개 | 34개 |
| `seed_months` | (선택) 시기를 타는 시드의 **달 목록** `{시드 글: [달, …]}`(2026-11-02, 이슈 #92 — 가을에 '봄맞이 대청소' 초안이 나온 일). 글이 한 글자라도 다르면 적용되지 않으므로 키는 `seed_topics`에 있는 글이어야 하고(레지스트리 검증), 달은 1~12의 겹치지 않는 정수다. `pick_topic`이 오늘(KST) 달이 목록에 없는 시드를 건너뛴다. **목록에 없는 시드·LLM이 제안한 주제**는 주제에 쓰인 계절 낱말(`season_fits`)로 걸러 **지금 계절이나 다음 계절(미리 준비)** 이 아닌 계절 이야기를 버린다(계절은 한국 기준 봄 3~5월·여름 6~8월·가을 9~11월·겨울 12~2월). 계절 낱말은 한국어는 낱말 첫머리에서만(`돌봄`의 `봄`은 아님), 영어는 spring·summer·autumn·winter(`fall`은 `fall asleep` 때문에 제외). 수동 `topic`(`--topic`)은 이 검사를 거치지 않는다. 또 주제 확장 지시문 맨 앞에 "오늘은 …이고 한국은 …이다" 한 줄이 붙고(모든 프로필), **`seed_months`를 가진 프로필에만** 글 쓰기 프롬프트에 `[작성 시점]`(영어는 `[Timing]`) 안내가 `[추가 규칙]` 앞에 붙어 글 안의 날씨·행사·준비물이 지금 시기와 맞게 한다(`build_prompt(…, today)`; 날짜를 주지 않거나 수동 주제이거나 `seed_months`가 없으면 예전과 글자 하나 다르지 않다). 한계: 계절 낱말 목록(`topics._SEASON_WORDS`)은 모든 표현을 담지 못하고(예: 어린이날·단오 같은 날 이름은 일부만), 지난 계절 물건을 정리하는 주제(3월의 `겨울옷 보관`)도 '지난 계절 이야기'로 버려진다. 명절·절기는 날짜가 해마다 달라 달 단위 목록은 근사값이다 | 네이버·AI 도구 프로필에 15개·2개 | 없음 |

레지스트리 검증(`registry.validate_profile`, 검증기 REG-1)은 위 필수 항목과 함께 ① 모든 정규식이 컴파일되는지, ② **빈 문자열에 맞는 정규식**(끝에 `|`가 남은 것 같은 실수 — 금지 목록이면 모든 글이 탈락하고 `body_safe_patterns`면 모든 문장을 건너뛰어 가드레일이 조용히 꺼진다)이 없는지, ③ 시드가 금지 주제 목록을 통과하는지, ④ `language`가 지원 언어인지, ⑤ 비율 필드·`prompt_extra`·`topic_expand_prompt`의 형식을 본다. 레지스트리 항목은 추가로 ⑥ 블로그의 `languages`에 프로필의 `language`가 들어 있어야 한다(영문 블로그에 한국어 프로필을 쓰는 어긋남 — D-32 — 이 다시 생기지 않게).

응답 머리표는 한국어 프롬프트가 `제목:/라벨:/내용:`, 영어 프롬프트가 `Title:/Labels:/Content:`다. 파서(`gates.parse_labeled_post`)는 한국어 머리표를 먼저 보고(한국어 응답의 결과·오류 문구는 그대로), 온전하지 않을 때만 영어 머리표를 본다. 두 가지를 섞어 빈 항목을 채우지는 않는다.

### 가드레일: 같은 위험 영역을 세 곳에서 막는다

위험 영역은 질병·치료·약·보충제·진단·임신·영유아·체중 감량(G-C4). 수동 작성 경로가 없어 모든 글이 자동 생성이므로, 모델이 안전한 주제를 받고도 위험한 내용으로 흐를 수 있다. 그래서 주제에만 걸던 규칙을 생성물에도 건다(운영자 승인 2026-10-26).

| 지점 | 검사 대상 | 쓰는 목록 | 예외 | 코드 |
|------|-----------|-----------|------|------|
| (a) 주제 후보 | 시드·LLM 확장 주제, **수동 `topic`** | `banned_topic_patterns` | 없음 | 후보에서 버림(`pipeline/topics.py`) · 수동 `topic`은 `TOPIC_BLOCKED`로 종료 2(`pipeline/run.py`) |
| (b) 제목 | 생성된 제목 | `banned_topic_patterns` | 없음 | `TITLE_TOPIC` |
| (b) 라벨 | 생성된 라벨 각각 | `banned_topic_patterns` | 없음 | `LABELS` |
| (c) 본문 | 정화된 본문 텍스트(면책을 붙이기 **전**) | `body_banned_patterns` | **절 단위**: `body_safe_patterns`에 맞는 절은 건너뛰되 `body_safe_veto_patterns`(용량)에도 맞으면 건너뛰지 않음 | `BODY_TOPIC` |
| (d) 단정 표현 | 제목+본문 전체 | `banned_patterns` | 없음 | `BANNED` |

`TITLE_TOPIC`·`BODY_TOPIC` 사유에는 걸린 낱말이 들어가(`'Melatonin'`, `'당뇨'`) 다음 시도의 프롬프트로 돌아가 모델이 그 문장을 뺀다. 낱말은 모델 출력에서 온 것이라 한 줄·40자로 접어서만 넣는다. 수동 `topic`(override)에도 러너가 (a)를 적용한다: 걸리면 Gemini·Blogger를 부르기 전에 종료 2(`TOPIC_BLOCKED`, 이력·초안 없음, 걸린 낱말은 로그·요약에)로 멈춘다 — 운영자가 직접 넣은 값이라 조용한 초록이 아니라 빨강으로 알린다(`INVALID_PUBLISH`와 같은 분류). 주제가 통과한 뒤 모델이 흐르는 경우는 (b)·(c)가 두 번째 방어선이다(시험이 고정).

비교하기 전에 글을 고른다(`gates._normalized`, 화면에 나가는 글은 바뀌지 않는다): ① NFKC(전각 영문·풀어 쓴 한글 자모), ② 보이지 않는 서식 문자(너비 0 공백·소프트 하이픈 등) 제거, ③ 굽은 따옴표(U+2019 등)와 특수 하이픈을 곧게. 모델이 영어 글에 굽은 따옴표를 자주 써서 ③이 없으면 `isn't a substitute for medical advice` 같은 안전한 면책이 탈락하고 `you won't need medication` 같은 단정이 통과한다. 키릴·그리스 문자로 바꿔치기한 낱말은 다루지 않는다 — 이 가드레일은 모델이 흐르는 것을 막는 것이지 일부러 피해 가는 입력을 막는 것이 아니다. 정규식은 모두 길이가 한정돼(`{0,3}` 같은 상한) 7,000자짜리 반복 입력에서도 가장 느린 경우가 약 0.1초다(시험이 2초 안에 끝나는지 본다).

**제목·라벨은 엄격하게, 본문은 '단정·조언 문맥'에 가깝게** 건다. 이유는 셋이다.

1. **본문에는 안전한 문장에도 위험 낱말이 들어간다.** "진단이나 치료를 대신하지 않습니다", "does not replace professional medical advice", "의사와 상담하세요", "if you are pregnant, check with your doctor" 같은 문장이다. 검사는 `append_disclosure`가 면책을 붙이기 전이라 프로필의 면책 문구 자체는 걸리지 않지만, 모델이 비슷한 문장을 본문에 쓸 수 있고 그것을 탈락시키면 안 된다. 그래서 전문가 상담 안내와 '의학 조언이 아님' 구절은 **절** 단위로 건너뛴다(`body_safe_patterns`, 아래 '절 단위 면제'). 효능 단정(`banned_patterns`)은 이 예외를 받지 않는다 — "의사와 상담하세요, 하지만 부작용은 전혀 없어요"는 걸린다.
2. **영어에는 일상어와 겹치는 낱말이 많다.** `treat yourself`·`a small treat`·`a dose of fresh air`·`time heals`·`home remedy` 같은 표현이다. 그래서 영어 본문 목록은 주제 목록에서 bare `treat`·`heal`·`remedy`·`immune`·`pharmacy`와 사람을 가리키는 `therapist`(의사·약사처럼 상담 안내에 흔히 나오고 그 자체가 위험 낱말은 아니다)를 빼고, `treat`는 증상·질병·통증 같은 **의료 대상**이 뒤따를 때만 막으며, `dose`는 `a dose of fresh air/sunshine/nature` 같은 관용구를 통과시킨다. 제목·라벨·주제는 짧고 우리가 정하는 자리라 `Treat Yourself` 같은 제목도 막는다.
3. **오탐의 비용이 크다.** 재시도 3회가 모두 탈락하면 그날 발행을 잃는다(`GATE_REJECTED`). 건강 느낌이 나지만 위험하지 않은 일상 문장 52개(수면·자세·카페인·수분·번아웃·두통 같은 낱말 포함)와 안전한 표본 문장 28개는 영어 본문 검사에서 탈락 0건이어야 한다고 시험이 고정한다(`tests/test_guardrails.py`).

한국어는 본문 목록과 주제 목록이 **같은 어휘**다(시험이 같음을 고정). 한국어 목록은 `치료`·`진단`·`처방`처럼 의료 어휘만 담고 있어 본문에서도 일상 문장과 겹치지 않기 때문이다(실제로 생성된 본문 5편은 탈락하지 않는다). 처음에는 28개뿐이라 영어가 막는 질환·약·감량 낱말이 한국어에는 하나도 없었고(D-64 ⑥ b), 한국어 프로필을 쓰는 블로그가 생기기 전에 56개로 늘렸다. 영어만 본문 목록이 주제 목록의 부분집합이다(`immunity`는 본문에도, 형용사 `immune`은 본문에서 뺀다).

본문 예외(`body_safe_patterns`)는 둘이다. ① 상담 안내: 상담·문의·확인 동사와 의사·약사·전문가·의료진·병원 같은 전문가 낱말이 같은 절에 있는 것(영어는 `consult`·`talk to`·`check with`·`ask`·`see` … `doctor`·`pharmacist`·`healthcare professional` …). ② 면책: "진단·치료·의학적 조언을 대신하지 않는다 / is not a substitute for … medical advice, diagnosis or treatment / is for informational purposes only".

### 절 단위 면제 (D-64 ⑥ a)

예외는 **문장**이 아니라 **절** 단위다. 문장 전체를 면제하면 "Magnesium supplements may help you sleep, but talk to your doctor first."처럼 위험한 권유 뒤에 상담 구절을 붙인 문장이 통째로 통과한다(독립 검증 2026-10-26). 그래서 ① 본문을 `.`·`!`·`?`·줄바꿈(`<li>` 같은 목록 항목은 마침표 없이 끝나므로 줄바꿈이 문장 경계다)으로 문장으로 나눈 뒤, ② 각 문장을 **절 경계**에서 더 쪼갠다.

| 경계 | 어디에 있나 | 예 |
|------|-------------|----|
| `;` `:` `—` `--`, 양쪽에 공백이 있는 하이픈(엔 대시는 비교 전에 하이픈으로 바뀐다) | 코드(`gates._CLAUSE_PUNCTUATION`, 모든 언어 공통) | `…help you sleep; check with your doctor` |
| 영어 접속어 | 프로필 `body_clause_split_patterns` | `, but`·` but `·`, though`·` although `·`, so`·`, yet`·`, while`·`, then`·`, however,`·`, and ask…`(`and` 뒤에 상담·권유 동사나 대명사가 올 때)·` and ask…`·괄호 안에서 시작하는 상담 구절 `(ask your doctor)` |
| 영어 접속어 + 상담 구절(**연결어 앞의 쉼표도 바로 뒤의 쉼표도 있어도 없어도 된다**) | 프로필 `body_clause_split_patterns` | `so ask your doctor`·`so, ask…`·`or ask…`·`because/since/as…`·`unless you ask…`·`otherwise/therefore/thus/hence/plus…`·`however/accordingly/consequently/for this reason/nevertheless/nonetheless/that said…`·`which is why you should talk to…`·`meaning you can ask…`·`and make sure to ask…` — 접속어 바로 뒤에(또는 도입구 뒤에) 상담 동사 `talk to`·`speak with`·`check with`·`consult`·`ask`·`refer to`(`asking`·`talking to` 같은 동명사도)와 전문가 낱말이 올 때만 가른다. 도입구는 `you should`·`you might want to`·`you'd better`·`you really should`·`make sure to`·`remember to`·`it is wise to`·`it would be wise to`·`it makes sense to`·`I would suggest`·`we recommend`·`please do`·`kindly`·`don't forget to`·`do not hesitate to`·`feel free to`·`take a moment to`와 3인칭 주어 `people should`·`they should`·`everyone should`…이고 두 겹까지(`you should make sure to`) 이어진다. 상담 부사 `please`·`also`·`always`·`just`·`first`·`definitely`·`probably`·`really`·`certainly`·`simply`는 몇 개든 끼고 뒤에 쉼표가 붙어도 된다. `see`·`call`·`visit`·`contact`·`seek`(동명사 포함)은 인과·순서 접속어(`so`·`then`·`because`·`unless`…)와 쓰일 때만 가른다. 상담 동사와 전문가 낱말 사이는 최대 4단어다 |
| 한국어 연결 어미 | 프로필 `body_clause_split_patterns` | `~지만`·`~하되`/`~드시되`·`~는데`·`~으나`·`~면서`·`~으며`·`~니까`, `, 그러나/하지만/다만…`(바로 뒤의 쉼표도), `~고`·`~고,` 뒤에 상담 구절이 이어질 때, 괄호 안의 상담 구절(`(먼저 의사와 …)`). 상담 구절의 첫머리는 `의사`·`약사`·`전문가`·`전문의`·`의료진`·`병원`·`상담`·`문의`·`주치의`·`한의원`·`영양사`이고 앞에 `가까운`·`담당`·`전문`·`주변`·`동네`·`의료`·`건강`·`치과`·`한`(가까운 병원·담당 의사·의료 전문가·한의사)이나 부사 `꼭`·`반드시`·`먼저`·`항상`·`우선`·`일단`·`미리`·`한번`이 셋까지 붙어도 된다 — 안전 패턴(`body_safe_patterns`)이 인식하는 상담 낱말 가운데 흔한 것을 같이 넣었지만 두 목록이 완전히 같지는 않다(어긋나면 `그래서 주치의와 상담하세요`처럼 안전 패턴만 알아서 면제가 남는다. 남은 어긋남: 안전 패턴 [1]은 `진료·진찰·방문·도움·조언`+10자 안의 `의사·약사·전문가·전문의·의료진·병원` 같은 '행위 먼저' 표현도 면제로 인식하지만 경계 앞내다보기는 `상담·문의`만 받고, 상담 낱말 앞 수식어가 닫힌 목록이라 `내과`·`산부인과`·`정신건강의학과`·`믿을 만한`·`해당 분야`·`가족 주치의` 같은 말이 붙으면 면제만 남는다(독립 검증 V-1 — 한글 Blogger 를 켜기 전에 목록을 한 번 더 점검)) |
| 한국어 접속 부사·`서` 어미 | 프로필 `body_clause_split_patterns` | `, 그러므로/그러니/그러니까/그렇기 때문에/이 때문에/그런 이유로`(바로 뒤의 쉼표도), `~서`(`돼서`·`그래서`·`따라서`·`고 나서`·바로 뒤의 쉼표도) 뒤에 상담 구절이 이어질 때. 장소·출처의 `에서`(`병원에서 의사와 …`)·`에게서`·`한테서`와, 후치사·부사처럼 쓰인 `~서`(`에 대해서`·`에 관해서`·`을 위해서`·`을 통해서`·`로 인해서`·`에 비해서`·`에 의해서`·`과 관련해서`·`로서`·`에 따라서`·`에 앞서`·`여기서`·`어디서`)는 가르지 않는다 — 접속 어미가 아니라서 `보충제에 대해서 의사와 상담하세요.` 같은 정상 안내를 막지 않는다(`준비해서`·`소통해서`·`동의해서`는 접속 어미라 그대로 가른다) |

③ 절마다 `body_safe_patterns`에 맞으면 위험 낱말을 건너뛴다. ④ 다만 `body_safe_veto_patterns`(용량: `400 mg`·`5000 IU`·`400mg`·`밀리그램`에 더해 `0.4 g`·`10,000 units`·`2 capsules`·`a 400-mg tablet`·`four hundred milligrams`·`400mgs`·`100 ug`·`2 softgels`·`3 gummies`, 한국어 `2알`·`반 알`·`두 캡슐`)에도 맞는 절은 **건너뛰지 않는다** — 용량을 적은 글은 상담 구절이 있어도 막는다("Ask your doctor whether 400 mg of magnesium is right for you."). 면제 취소는 면제를 거두는 것뿐이라 그 절에 막는 낱말(`supplements`·`melatonin` 등)이 있을 때 막힌다. 용량 낱말 자체를 막는 목록(`banned_*`의 `mg`·`IU` 패턴)은 넓히지 않았다 — `Take 400 milligrams of magnesium before bed.`는 상담 구절도 막는 낱말도 없어 통과한다(D-64 ⑦ N-3). 프롬프트도 용량을 쓰지 말라고 한다. 단위 `g`는 영어·한국어 모두 대소문자를 구분한다(`5 g`은 용량, `a 5G phone`·`5G 요금제`는 아니다). `6 glasses of water`·`B12 tablets`·`a phone tablet stand`·`two gramophone records`·`2정거장`·`5gb`도 읽지 않는다 — 시험 `test_everyday_counting_words_are_not_doses`가 문장마다 금지 낱말과 상담 구절을 같이 넣어 면제 취소가 잘못 읽으면 막히게 고정한다(D-64 ⑧ N2-5). 일상어로도 쓰이는 단위(`ml`·`teaspoon`·`tablespoon`·`tabs`(브라우저 탭)·`a gram`(`a gram of curiosity`)·`스푼`·`2개`)는 읽지 않는다 — 읽으면 `Ask your doctor about melatonin and 250 ml of water.` 같은 문장이 오탐이 된다. 숫자+단위로 읽히는 일상 표현(`2 tablets of rest`·`10 grams of sugar`·`3 units of study`·`한 정도`)은 상담 구절·금지 낱말과 한 절에 있을 때만 막히므로 드물다.

계속 통과하는 것: 질환·임신·약을 이름 붙인 정상 상담 안내는 한 절이라 그대로 면제된다(운영자 결정 3번) — "If you are pregnant, talk to your doctor before changing your routine.", "Check with your doctor before trying a new supplement routine.", "임신 중이거나 약을 복용 중이라면 의사와 상담한 뒤 시작하세요." 쉼표로 나열한 병명("asthma, diabetes, and high blood pressure")은 `, and` 뒤가 새 절이 아니라서 가르지 않고, 낱말 안의 하이픈(`well-known`)·범위(`2-3`)도 가르지 않는다. 효능 단정(`banned_patterns`)은 절 단위 면제와 무관하게 늘 막는다.

**알려진 과잉 차단(트레이드오프)**: 병명·임신을 이름 붙인 절과 상담 구절이 접속어·문장부호로 나뉜 정상 안내도 이제 막는다 — "Pregnancy can change your needs, so talk to your doctor.", "If you have a health condition—such as diabetes or high blood pressure—talk to your doctor …", "Who should check with a doctor first: pregnant women, people with diabetes …", "Some people take supplements; if you do, talk to your doctor first.", "임신 중에는 몸 상태가 달라질 수 있으니 의사와 상담하세요." 이 문장들은 독립 검증이 막으라고 한 "Vitamin D supplements may lower your blood pressure, so ask your doctor."와 모양이 같아(위험 낱말이 든 절 + 접속어·문장부호 + 상담 절) 구조로는 가를 수 없다. 모델이 쓸 법한 상담 안내 40문장(영어 30·한국어 10)으로 재 보면 막히는 문장이 옛 main 2개에서 7개로 늘었다. 같은 뜻을 한 절로 쓰면 통과하고(`, such as …,`·`Because pregnancy can change your needs, talk to your doctor.`·`~ 수 있어 의사와 상담하세요`), 영어 프롬프트가 질환·임신을 쓰지 말라고 하므로 실제 빈도는 낮을 것이다. 막히면 걸린 낱말이 재시도 사유로 돌아가 모델이 그 문장을 뺀다. 풀려면 `gates._CLAUSE_PUNCTUATION`(`—`·`:`·`;`)과 프로필 `body_clause_split_patterns`(`, so`·`으니`)에서 경계를 빼면 되지만, 그러면 검증자의 문장도 통과하므로 운영자·총괄의 결정이다. 시험 `STRICT_TRADE_OFF_*`가 지금의 결정을 고정한다. 쉼표 없는 접속어와 도입구까지 닫은 2차 보강(D-64 ⑦ N-1)도 같은 값을 치른다 — 검증자의 정상 안내 표본(영어 42·한국어 15)에서는 새로 막히는 문장이 0개지만, 내가 쓴 정상 안내 68문장(영어 47·한국어 21)에서는 14문장이 새로 막힌다("Medication can interact with food, which is why you should talk to your doctor."·"Do not start any new supplement unless you check with your doctor first."·"People with asthma can then ask their doctor about stretching."·"Pregnant women should rest and then check with their doctor …"·"Pregnant women should rest, otherwise check with their doctor."·"임신 중이라서 의사와 상담이 필요해요."·"혈압이 걱정돼서 병원을 방문하세요." 등 — 측정에 쓴 표본은 저장소 밖이고, 대표 문장만 `STRICT_TRADE_OFF_*`로 고정한다). 3차 보강(D-64 ⑧)은 연결어 앞뒤의 쉼표·도입구·3인칭 주어·동명사·새 연결어와 한국어 상담 낱말·`그러므로` 계열 접속 부사까지 더 닫았지만 같은 표본들에서 **새 오탐이 0개**다 — 검증자 caveat 75문장 중 막히는 문장은 2차 보강 뒤와 같은 38개(main은 8개), 검증자 정상 안내 영어 42·한국어 15는 그대로 8·1, 내 정상 안내 68문장도 그대로 12·5(main은 3·0), 8만 문장 생성 말뭉치의 일상 문장(`benign`)은 영어·한국어 모두 새로 막힌 것이 없다. 이번에 새로 쓴 자연스러운 정상 안내(영어 26·한국어 20 — 저장소 밖)에서는 영어 4문장(`Diabetes affects people differently, therefore, you should ask your doctor.`·`Some medications cause drowsiness, so, please check with your pharmacist before driving.`·`Heart conditions vary a lot, accordingly check with your doctor before you begin.`·`People with diabetes differ, hence they should talk to their doctor.`)과 한국어 6문장(`임신 중이라서 주치의와 상담이 필요해요.`·`임신 중에는 몸 상태가 달라질 수 있어요, 그렇기 때문에 의사와 상담하세요.` 등)이 같은 모양이라 새로 막히고, 한국어 8문장(`보충제에 대해서 의사와 상담하세요.`·`혈압에 따라서 …`·`보충제를 시작하기에 앞서 …` 같은 후치사 `~서`)은 풀렸다. **영어 `or`·`unless`·`, then` 계열은 풀지 않고 결정을 고정했다(2차 델타 검증 N2-2)**: 정상 안내 caveat 75문장 중 막히는 문장이 main 8개에서 2차 보강 뒤 38개로 늘었고 `or`가 가장 크다(검증자 계산으로 `or`를 빼면 새 오탐이 30개에서 17개). `Stay home if you have symptoms, or talk to a healthcare professional.`·`If you have diabetes, keep the routine gentle or check with your doctor.`·`Avoid this exercise if you have asthma unless you check with your doctor.`·`If you are pregnant, then check with your doctor first.` 같은 문장이 막히고 시험 `STRICT_TRADE_OFF_EN`이 그 값을 고정한다. 풀지 말지는 첫 실제 영어 초안의 `BODY_TOPIC` 빈도를 보고 정한다(`WORKLOG.md`에 같은 줄).

**한계**: 쉼표만으로 이은 상담 구절은 여전히 면제된다 — 쉼표 이음("Magnesium supplements help you sleep, talk to your doctor first.")·`, please`·`, just`·`, also`·`, of course,`·`, if you want,`·`, remember to`·`, be sure to`·`, make sure to`·한국어 `~는 점, 의사와 …`, 그리고 꼬리 구절("…, after checking with your doctor"). 쉼표 뒤 명령형을 경계로 삼으면 정상 안내 "If you are pregnant, talk to your doctor"가 깨져서 일부러 그렇게 두었다(시험 `ConnectorGridTest`가 이 목록을 고정한다). 상담 구절이 앞에 오고 위험한 권유가 쉼표 없는 `and try …`·`, and many people find …`로 뒤따르는 문장도 이번에는 가르지 않았다. `, then` 조건문("If you are pregnant, then check with your doctor first.")과 "stop and consult"처럼 정상 안내가 막히는 과잉 차단은 고치지 않았다 — 위 '알려진 과잉 차단'에서 `or`·`unless`와 함께 결정을 고정했다(D-64 ⑦ N-2, ⑧ N2-2). 3차 보강 뒤에도 영어에서 열려 있는 것: 연결어 뒤에 부사절이 끼면 통과한다(`so if in doubt, ask…`·`so to be safe, ask…`·`so of course, ask…` — 조건절 뒤 쉼표 + 상담 구절과 구별할 수 없다). 상담 구절을 앞세우지 않는 연결어(`so that you can ask…`·`in case you want to ask…`·`still`·`either way`·`regardless`)와 쉼표 뒤 부사구(`, to be safe, ask…`·`, to be sure, ask…`·`, for safety ask…` — 조건절 뒤 쉼표 + 상담 구절과 같은 모양)도 그대로다. 수식어가 붙은 3인칭 주어(`so anyone taking medication should ask…`·`so those with health concerns should…`)는 병렬 주어 "Pregnant women and anyone taking medication should talk to their doctor."를 막아 버려서 넣지 않았다. 상담 동사와 전문가 낱말 사이는 4단어까지만 본다(`ask your very kind local family doctor`는 통과). 도입구는 목록이라 목록에 없는 말(`you are advised to`·`it is best that you`·`I'd say`)은 열려 있다. 약한 동사(`see`·`call`·`visit`·`contact`·`seek`)는 `or`·`while`·`as`와 쓰이면 가르지 않는다('take a break or see a specialist'를 막지 않으려고). 한국어는 `~므로`·`~기 때문에`·`~다 보니`·`~거나`·`~든지`·`또는`·`아니면`·`또한`·`게다가`·`그러면`·`물론`으로 이은 상담 구절이 열려 있다 — `~므로`를 닫으면 검증자의 정상 안내 "임신 중에는 몸 상태가 달라지므로 의사와 상담하세요."가 새로 막히고, `거나`·`또는`을 닫으면 "증상이 계속되면 쉬거나 병원을 방문하세요." 같은 흔한 정상 안내가 막힌다(영어 `or`와 같은 값이라 첫 한국어 초안을 보고 정한다). 용량은 일상어와 겹치는 단위(`ml`·`teaspoon`·`tablespoon`·`tabs`·`a gram`·`스푼`·`2개`)를 읽지 않는다. 한 문단 안에서 줄을 바꿔 쓴 문장은 줄바꿈이 문장 경계라 두 낱말 용어가 줄 끝에서 갈리면(`blood⏎pressure`) 놓친다. 한 문장에 다른 언어의 낱말이 섞이면(영문 글의 `당뇨`) 그 프로필의 목록으로는 걸리지 않는다 — 언어 게이트는 영문 글에서 라틴 문자가 90% 미만일 때(한국어 글은 한글이 50% 미만일 때)만 막으므로 낱말 한두 개는 지나간다.

### 한국어 ↔ 영어 대응표 (`banned_topic_patterns`)

영어는 단어 경계(`\b`)와 굴절형(treat·treats·treated·treating·treatment)을 명시해 `secure`·`manicure`(cure), `cancel`·`Cancun`(cancer), `dosa`(dose), `insulation`(insulin), `pillow`(pill), `retreat`(treat), `meditation`(medication), `surge`(surgery), `patience`(patients)가 걸리지 않는다.

| 위험 영역 | 한국어 낱말 | 영어 패턴(굴절형 포함) |
|-----------|-------------|-------------------------|
| 치료·완치 | 치료, 완치, 요법 | `treat`·`treats`·`treated`·`treating`·`treatment(s)`, `cure`(s/d)·`curing`·`curable`, `heal`(s/ed/ing/er), `remedy`·`remedies`, `therapy`·`therapies`·`therapist`·`therapeutic` |
| 진단·처방 | 진단, 처방 | `diagnose`(s/d)·`diagnosing`·`diagnosis`·`diagnostic`, `prescribe`(s/d)·`prescribing`·`prescription(s)` |
| 의료·시술 | 의료, 수술, 시술, 주사, 한약, 임상, 접종, 스테로이드, 침술·카이로프랙틱 | `medical(ly)`, `medicine`·`medicinal`, `medication(s)`·`medicate`, `meds`, `clinical(ly)`, `surgery`·`surgical`·`surgeon`, `injection(s)`·`injectable`, `vaccine`·`vaccination`, `steroid(s)`, `acupuncture`, `chiropractic`(한약은 medicine·remedy·supplement가 포괄) |
| 질병 일반 | 질환, 질병, 증상, 환자, 감염 | `disease(s)`, `illness(es)`, `disorder(s)`, `syndrome(s)`, `symptom(s)`, `patients`, `infection(s)`, `inflammation`·`inflammatory`, `chronic pain/fatigue/illness/disease/condition`(하이픈 포함) |
| 암 | 암(독립된 낱말), 종양, 항암, 백혈병, 림프종 | `cancer`(s/ous), `tumor`·`tumour`, `chemo(therapy)`, `oncology`, `leukemia`·`melanoma`·`lymphoma` |
| 당뇨·혈압·심장 | 당뇨, 혈압(고혈압·저혈압 포함), 혈당, 콜레스테롤, 심장병·심근경색·뇌졸중·협심증·부정맥·동맥경화·심혈관 | `diabetes`·`diabetic`·`prediabetes`, `insulin`, `hypertension`·`hypotension`, `blood pressure/sugar/glucose`(`blood-pressure`·`bloodpressure` 포함), `cholesterol`·`triglycerides`, `heart disease/attack/failure/condition`, `cardiac`·`cardiovascular`, `stroke` |
| 정신 건강 | 우울증, 공황, 자살, 자해, 치매, 자폐·조현병·알츠하이머·파킨슨·양극성·강박증·불안장애·섭식장애·거식증·폭식증 | `depression`·`depressive`·`depressed`·`antidepressant`, `anxiety disorder/attack`, `panic attack/disorder`, `bipolar`·`schizophrenia`·`psychosis`·`PTSD`·`OCD`·`ADHD`·`autism`·`dementia`·`alzheimer`·`parkinson`, `mental illness/disorder/health condition…`, `eating disorder`·`anorexia`·`bulimia`, `suicide`·`suicidal`, `self-harm`·`self harm`·`self-injury`, `overdose` |
| 그 밖의 질환명 | 불면, 편두통, 천식, 관절염, 갑상선, 빈혈, 비만, 골다공증, 지방간, 간염, 뇌전증, 갱년기·폐경 | `insomnia`, `sleep apnea`, `arthritis`, `asthma`, `COPD`, `epilepsy`·`seizure`, `migraine`, `fibromyalgia`, `thyroid`, `anemia`, `obese`·`obesity`, `osteoporosis`, `hepatitis`, `cirrhosis`, `fatty liver`, `kidney disease/stones/failure`, `covid`·`coronavirus`, `HIV`, `menopause`(`perimenopause`·`postmenopausal`) |
| 약물·복용 | 약물, 복용, 항생제·진통제·수면제·해열제·항우울제·소염제·알약, 용량(`400mg`·`밀리그램`) | `drug(s)`, `pill(s)`, `pharmacy`·`pharmacist`, `antibiotic`·`painkiller`·`pain reliever`·`ibuprofen`·`acetaminophen`·`paracetamol`·`aspirin`·`NSAID`·`opioid`·`sedative`·`antihistamine`·`benzodiazepine`, `over-the-counter`·`OTC`, `dose`·`doses`·`dosed`·`dosing`·`dosage`, `5 mg`·`200mcg`·`IU` 같은 용량, `sleep(ing) aid/tablet/capsule` |
| 보충제·영양제 | 보충제, 영양제, 건강기능식품, 멜라토닌, 종합·멀티 비타민·비타민제 | `supplement`(s/ed/ing)·`supplementation`, `multivitamin`, `vitamin pills/tablets/capsules/gummies`, `melatonin`·`ashwagandha`·`CBD`·`cannabis`·`marijuana`·`THC`·`creatine` |
| 임신·영유아 | 임신, 태아, 영유아, 신생아, 임산부, 산모, 출산 | `pregnant`·`pregnancy`, `prenatal`·`postnatal`·`postpartum`·`antenatal`, `expectant`·`expecting mothers`, `miscarriage`·`fertility`, `breastfeeding`·`lactation`·`nursing mothers`, `fetus`·`fetal`·`foetus`, `infant(s)`·`newborn(s)`·`babies`·`toddler(s)`·`neonatal`·`pediatric` |
| 체중 감량·다이어트·디톡스 | 체중 감량, 다이어트, 체지방·지방 연소·지방 분해, 슬리밍, 디톡스, 단식, 키토·저탄고지 | `weight loss`·`weight-loss`, `lose weight/fat`·`lose 10 pounds`, `fat burn(ing/er)`·`burn belly fat`, `slimming`·`slim down`, `crash diet`·`fad diet`·`keto`·`fasting`·`starve`·`calorie deficit`, `detox`(es/ification)·`cleanse`, `dieting`·`diet plan/program/pills/menu/…`(단독 `diet`·`balanced diet`는 일상어라 막지 않는다), `shed pounds`·`drop a few kilos`, `body/belly/visceral fat` |
| 간 건강 | 간 건강·간 기능·간 수치·간 질환·간 해독(`간`은 한 글자라 앞에 한글이 없을 때만) | `liver health/function/support/damage/care/cleanse/detox/enzymes/disease`, `healthy liver`, `support your liver` |
| 면역 | 면역(면역력 포함) | `immune`·`immunity` — 본문 목록에는 형용사 `immune`(`immune to criticism`)을 빼고 `immunity`만 둔다 |

영어 본문 목록은 이 표에서 `heal`·`remedy`·`immune`(형용사)·`pharmacy`·`therapist`를 빼고, `treat`는 의료 대상이 뒤따를 때만 막는다. 두 언어 모두 일상 표현과 겹치는 `pain`·`vitamin`(단독)·`allergy`·`kids`(한국어 `통증`·`비타민`·`알레르기`·`아이`)는 넣지 않았다 — 어디까지 막을지는 열린 운영자 결정이다(D-64 ④. 더 엄격하게 하려면 이 표에 한 줄씩 추가하고 `tests/test_guardrails.py`의 표본을 같이 바꾼다).

**한국어에서 일부러 뺀 영어 대응 낱말**(일상어와 겹쳐 정상 글이 탈락한다): `백신`(컴퓨터 백신 — `접종`만 넣었다), `해독`(암호 해독), `코로나`(시기를 가리키는 일상어), `수유`(수유동·수유역), `감량`(쓰레기 감량), `용량`(배터리 용량), `뜸`(밥 뜸 들이다), `간질`(간질간질), `약`(약 10분), `살 빼`(동사 활용과 겹침), `불안`·`우울감`·`두통`·`변비`·`탈모`·`관절`(영어도 `anxiety`(단독)·`headache`·`constipation`·`hair loss`·`joints`는 막지 않는다). 영어에만 있는 것: `cleanse`·`starve`·`calorie deficit`·`ashwagandha`·`CBD`·`cannabis`·`marijuana`·`THC`·`creatine`·`pharmacy`·`fertility`·`miscarriage`.

### 한국어 프로필에 적용한 근거

권장대로 한국어 프로필(`blogger_practical_ko`)에도 같은 가드레일을 적용했다. 근거: ① 위험(YMYL)·광고 계정·파이프라인이 같아 언어에 따라 안전선이 달라질 이유가 없다. ② 지금 이 프로필(`blogger_practical_ko`)을 쓰는 블로그가 없어(macat0722는 영문으로 전환했고, 한글 Blogger kcyoon 은 별도 프로필 `blogger_ai_tools_ko` 를 쓴다 — 아래) 운영 중인 흐름이 바뀌지 않는다. ③ 적용 전후로 확인했다 — 기존 시험이 `make_root`(임시 저장소가 영문 항목을 한국어 프로필·프롬프트로 바꿔 쓰게 함) 외에는 수정 없이 통과하고, 한국어 시드 32개·스텁 글·실제로 생성돼 이력에 남은 제목 5개·본문 5편이 새 제목·본문 검사를 통과한다. ④ 이 확인에서 **오탐 1건**을 찾아 고쳤다: 실제 생성 글의 "딱 3분만 투자해서"가 `자해`(자기 해침)와 겹쳐 본문 검사에 걸렸다. 한국어 낱말은 어절 중간 일치가 흔해서, 주제 목록의 `자해`를 `(?<![가-힣])자해`(앞에 한글이 없을 때만)로, `주사`를 `주사(?!위)`(주사위 제외)로 고쳤다. 이 목록이 제목·라벨에도 걸리게 됐기 때문에(제목 "3분 투자해서 …"는 흔하다) 필요한 수정이고, 걸리지 않게 된 것은 `비자해`처럼 실제로 쓰지 않는 합성어뿐이다. ⑤ 목록을 28개에서 56개로 늘린 보강(D-64 ⑥ b·f)도 같은 방식으로 확인했다 — 실제로 생성된 글 5편의 제목·라벨·주제와 본문 문장 40개, 한국어 일상 문장 20개, 독립 검증이 쓴 한국어 32문장에서 오탐이 0건이다(`간 건강`은 `시간 건강`과, `단식`은 `간단식`과 겹치지 않게 앞에 한글이 없을 때만 막는다).

### 한글 AI·도구 프로필(`blogger_ai_tools_ko`, 작업 D — 한글 Blogger kcyoon, 모드 draft)

일상 속 AI·디지털 도구 활용법(약 70%)과 집·살림 정리 습관(약 30%)을 다루는 한국어 Blogger용이다. `blogger_practical_ko`와 **같은 필드 구조**(금지 패턴·절 단위 상담 구절 면제·누출 검사·길이·구조·유사도·쿨다운)를 쓰고, 이 블로그에 맞게 다음이 다르다.

| 항목 | `blogger_practical_ko` | `blogger_ai_tools_ko` | 이유 |
|------|------------------------|------------------------|------|
| 주제 범위 | 생활 습관 | AI·디지털 도구 약 70% + 집·살림 약 30%(`_seed_mix`는 문서용) | 운영자 결정(D5) |
| 시드 | 32개 | **36개**(AI·디지털 26 + 집·살림 10, 35~55자) | 모두 금지 주제 목록을 통과해야 한다(레지스트리 검증) |
| `topic_expand_prompt` | 없음(코드의 기본 지시문) | 있음 — 시드를 다 쓴 뒤 70:30으로 새 주제를 청한다 | 주제 비율을 지키려고 |
| `banned_patterns`(제목+본문, 예외 없음) | 10개 | **30개** | 지어낸 개인 경험("직접 써 봤더니")·지어낸 수치·벤치마크("30% 빨라집니다")·지어낸 인용·후기·연구·인터뷰, 단정·보장("100% 안전", "해킹 걱정이 전혀 없어요"), 요금제·한도 주장("월 9,900원", "하루 50회"), 광고·제휴 어조("강력 추천", "할인 코드", "협찬"), 링크·주소·이메일 |
| `banned_topic_patterns` · `body_banned_patterns` | 56개 | **63개** | 건강 주장에 **의료·법률·세금·대출·투자·보험 어휘**(소송·변호사·합의금·연말정산·대출·주식·코인·보험료 …)를 더했다. AI·디지털 글에서 흔한 낱말(`비밀번호`·`감염`(악성코드)·`예방`·`약`(약 10분)·`todo`·`전세계`·`고소한`·`주식회사`·`담보`)이 정상 글을 막지 않도록 어절 경계·부정 전방 탐색으로 좁혔다(`비밀(?!번호)`·`전세(?!계)`·`고소(?!한)`·`(?<![가-힣])암(?![가-힣])`·`약` 앞 글자 제한·`감염`은 의료 맥락만) |
| `leak_patterns` | 12개 | 16개 | AI 자기 언급("저는 AI 언어 모델이라서")·"죄송합니다 …"·"다음은 요청하신 …"·`[링크 삽입]`·`TODO:` 같은 응답 잔재. 이 블로그가 AI 도구를 다뤄 `AI 어시스턴트`·`언어 모델`이라는 **낱말 자체는 막지 않는다** |
| `allow_links` | `false` | `false` | 링크·주소·이메일은 지우거나 막는다(요금·한도·화면 이름이 바뀌어도 낡은 링크가 남지 않게) |
| `disclosure_html` | 생활 정보 | "AI의 도움을 받아 작성·편집한 일반 정보입니다. 도구의 기능·화면·요금은 자주 바뀌므로 … 공식 화면에서 확인하세요. 건강·법률·세금·금융·투자에 대한 전문적인 조언이 아니며 …" | 게시 직전에 항상 붙는다 |
| `min_hangul_ratio` | 0.5 | 0.6 | 영어로 쓴 글을 더 확실히 거르는 쪽으로 올렸다(영문 약어가 일부 섞인 한국어 글은 통과) |
| `prompt_extra` | 4줄 | 8줄 | 지어낸 경험·수치·인용 금지, 기능·요금·한도 단정 금지, 공식 화면 확인 안내 |

**프롬프트**(`.github/editorial/BLOGGER_PROMPT_KO_AI.md`)는 `[대상: Blogger 한글]` 머리와 12개 규칙의 `text` 블록(독자가 오늘 따라 할 수 있는 순서 중심, 직접 써 본 척 금지, 바뀔 수 있는 사실(요금·한도·화면 이름)을 단정하지 않기, 광고·제휴 어조 금지, 의료·법률·세금·투자 조언 금지, AI 답은 직접 확인하라는 안내, 링크·주소·이메일 금지, `제목:/라벨:/내용:` 출력)과 §6 '켜기 전에 운영자가 읽을 것'을 담는다. 켜기 전에 운영자가 시드 36개·금지 범위·AI 고지 문구·말투를 읽고 승인한다(T3).

**시험**: `tests/test_profile_ko_ai.py`(53개)가 구조·시드(35~55자, 36개 모두 게이트 통과)·게이트·상담 구절 면제 구조·**프롬프트 파일**(규칙 12개가 각각 말해야 하는 것·글 길이·제목 길이·소제목·라벨 수가 게이트 범위 안인지·출력 머리표를 러너의 파서가 읽는지, 독립 검증 N7)·**규칙 표**(규칙 71개 각각에 '걸려야 하는 표본'과 '걸리면 안 되는 표본')를 고정한다. 정상 한국어 문장 51개·정상 제목 16개는 0건 걸리고, 위반 본문 53개·위반 제목 16개는 모두 막힌다. 한계는 다른 프로필과 같다 — 걸리지 않는 우회 표현은 열려 있고(모델이 만든 글은 운영자가 초안함에서 읽고 게시한다), 의료·법률·금융 낱말이 아닌 **사실 오류**(틀린 설정 방법)는 게이트가 알 수 없다.

**영문 글의 번역·복제는 코드가 못 잡는다**(독립 검증 N2): 다른 블로그와의 제목 교차 중복(`DUP_OTHER`, 유사도 0.6 이상 탈락)은 글자 유사도라 **같은 언어 안에서만** 걸린다 — 한글 글은 한글 이력·Chance 한글 글과 겹치는 제목만 막고, 영문 글을 번역한 한글 제목은 유사도가 대체로 0.2 이하(독립 검증 측정 0.12~0.18)라 통과한다. 시드는 영문 시드의 번역이 아님을 시험이 고정하지만(`tests/test_profile_ko_ai.py`), 모델이 영문 글을 옮겨 쓰는지는 켜기 전과 첫 초안들에서 운영자가 눈으로 확인한다(`BLOGGER_PROMPT_KO_AI.md` §6의 7번, `ACTIONS_GUIDE.md` 3-12 한글 켜기 6번).

### 영어 시드(34개)

한국어 시드 32개 중 30개의 영어판(2개는 뺐다: 야식 충동·간식 기준 — 체중 관리·영양 주장으로 흐르기 쉽다. '잠이 안 올 때'는 문제 틀을 빼고 '자기 전 진정 루틴'으로, '운동·소화·비 오는 날 기분·피곤할 때 에너지'는 의학적 해석을 부르는 낱말을 풀어 다시 썼다)과 새 시드 4개(책상 정리·채소 더하기·주간 플래너·습관 쌓기). 생활 습관·수면 위생·책상 자세·산책·정리·식사 계획·스트레칭처럼 **의학적 주장이 필요 없는** 주제만이다. 영어는 같은 뜻이 더 길어서 35~55자(주제 길이 한도는 8~60자)다. 모든 시드는 레지스트리 검증과 시험에서 금지 주제 목록을 통과해야 하고, 시드마다 영어 스텁 글이 게이트 전체를 통과하는지, Chance 영·한 제목·한국어 이력과의 제목 유사도가 교차 중복 한도(0.6) 아래인지(측정한 최댓값 0.50)도 시험이 본다.

### 새 언어·새 블로그 프로필 체크리스트

1. 가장 가까운 프로필 JSON을 복사해 `name`·`language`·비율 필드·길이·목록·시드·`disclosure_html`·`prompt_extra`·`topic_expand_prompt`와, 본문 가드레일을 쓰면 `body_clause_split_patterns`(그 언어의 접속어·연결 어미)·`body_safe_veto_patterns`(용량 표기)를 그 언어로 만든다. 목록은 이 절의 대응표를 기준으로 낱말·굴절형을 정하고, 정규식에는 단어 경계를 둔다.
2. 새 `language` 값이면 `pipeline/gates.py`의 `SUPPORTED_LANGUAGES`와 `check_post`의 글 언어 검사에 그 언어를 더한다(현재 `ko`·`en`).
3. 프롬프트 파일(`.github/editorial/…`)을 만든다: `text` 코드 블록 안에 `{topic}`(영어는 줄 맨 앞 `Topic: {topic}`)과 출력 형식. 머리표는 `제목:/라벨:/내용:` 또는 `Title:/Labels:/Content:`(`gates._MARKER_SETS` — 새 머리표는 여기에 더한다).
4. `pipeline/stubs.py`가 그 언어의 글을 내도록 한다. 안 그러면 연습 실행(`--dry-run`·`연습 실행`)이 한국어 가짜 글로 언어 검사에서 탈락한다.
5. 시험: `tests/test_guardrails.py`의 막힘·통과 표본(부분 문자열 오탐 포함)을 새 언어로, 시드·스텁 통과, 임시 저장소(`make_root`)에서 가짜 LLM으로 한 편(통과·탈락·재작성).
6. `python -m pipeline.registry` → `python scripts/validate_repo.py` → `python -m unittest discover -s tests`. 레지스트리에는 `mode`를 직접(`off`로) 적는다.

**알려진 한계**: `pipeline/run.py`의 `build_prompt`가 `[추가 규칙]`·`[이전 시도에서 고쳐야 할 점]` 머리글을 한국어로 붙이고 탈락 사유도 한국어라, 영문 블로그의 프롬프트는 영어 본문에 한국어 머리글이 섞인다(모델은 이해하지만 영어로 통일하려면 `run.py`를 고쳐야 한다 — 범위 밖으로 남겼다, D-64 ③). 영어 글의 제목·라벨 중복 검사(`DUP_SAME`·`DUP_OTHER`)는 Chance 영어 제목과 한국어 이력에 그대로 쓰며(문자열 비교라 같은 언어 안의 중복만 막는다 — 영·한 번역 제목은 유사도가 대체로 0.2 이하라 못 잡는다), 영어 제목은 같은 틀("5 Simple Ways to …")이 반복돼 같은 블로그 안 유사도(0.72)에 걸릴 수 있다.

## 8. 로드맵과 완료 기준

| Phase | 내용 | 완료 기준 |
|-------|------|-----------|
| **0 (완료)** | 가드레일(검증기·CI·워치독), 레지스트리, Blogger 파이프라인, 문서 체계 | `validate_repo` 오류 0, 테스트 통과, `actionlint` 0건 |
| **1** | Blogger 가동: OAuth 프로덕션 전환 → token·Secrets → 초안 확인 → 자동 게시 | 연속 3회 정상 실행(`posted`), 워치독 이슈 0건 |
| **2** | Chance 안정화: D-01 이슈 수정 흐름 재구축(`pipeline/edits` — **코드 완료, Actions 관측 대기**), D-03 스킵 사유 가시화(분야 폴백·실행 요약, §4-1), 모델 목록 단일화(D-12) | 이슈 → 워크플로 E2E 시나리오 통과(Actions 첫 관측), 스킵 사유가 로그와 실행 요약에 남음(이력 파일에는 남기지 않는다) |
| **3** | 엔진 공용화: `generator.py`의 공통부(LLM·이미지·중복·검증)를 `pipeline/`으로 이관, `jekyll-git` 어댑터, `chanceblog.yml`도 매트릭스 | 골든 테스트(기존 산출물과 동등) + 2주 무사고 |
| **4** | 블로그 N개 온보딩, 공통 주제 풀(주제 하나를 블로그별로 다르게 변형), 일일 요약(비용·탈락률) | 플레이북 A로 신규 블로그 1개를 코드 수정 없이 온보딩 |
| **5 (제안)** | 통합 성과 대시보드: Looker Studio(코드 없음) → 필요하면 비공개 저장소의 수집기와 주간 비공개 리포트. 방문자·인기 글·AdSense 사이트별 수익. 대상은 공식 API가 있는 플랫폼(구글 계열) | [`ANALYTICS_PLAN.md`](./ANALYTICS_PLAN.md) §7의 사용자 결정 대기. 수치는 공개 채널에 올리지 않는다(G-O7) |

## 9. 설계 결정 요약

| 결정 | 이유 | 한계·대안 |
|------|------|-----------|
| JSON 레지스트리 | 표준 라이브러리만으로 읽고, AI·사람이 모두 고치기 쉽다 | 주석 불가 → `_doc` 필드와 이 문서로 보완 |
| Actions 매트릭스 | 블로그를 늘려도 워크플로 수정이 없다 | 병렬 push 경합 → `max-parallel: 1` + 재시도 |
| 이력을 저장소에 저장 | 단순·감사 가능·외부 DB 불필요 | 동시 실행 경합, 크기 증가 → 개수 상한, 블로그별 파일. 규모가 커지면 외부 저장소 검토 |
| 게이트 fail closed | 자동 게시의 최대 위험은 "나쁜 글이 나가는 것" | 탈락률이 높으면 프롬프트·프로필 조정(워치독 REJECT_STREAK) |
| 병합 부탁의 PR 은 워크플로가 만들되 **병합은 사람이**(`auto-pr.yml`, §4-6-3) | 운영자의 손을 한 번 줄이되 병합 판단은 사람에게 둔다. 권한이 contents 읽기·pull-requests 쓰기·actions 읽기뿐이라 병합·승인·라벨·코멘트 호출을 넣어도 병합은 못 한다 | 저장소 설정 'Allow GitHub Actions to create and approve pull requests' 가 꺼져 있으면 PR 을 못 만들고 경고만 남긴다(노란 배너). 앞선 병합 전 커밋을 품은 가지는 PR 을 안 만든다. 이 설정은 워크플로가 PR 을 '승인'하는 것도 허용하므로 워크플로에 승인 호출을 넣지 못하게 시험이 지킨다 |
| 이슈로 알림 | 사용자가 따로 대시보드를 볼 필요 없이 메일로 온다 | 알림이 많아지면 요약형으로 전환 |
| `workflow_dispatch`로 배포 | `GITHUB_TOKEN` push는 push 이벤트를 만들지 않으므로(예외: dispatch) | PAT·GitHub App 방식은 시크릿이 늘어 채택하지 않음 |
| Chance 승인 흐름은 초안 PR + 이력 항목만 main 에 따로 커밋(§4-4) | 사람이 병합해야 공개(수동 검토 없는 자동 생성 콘텐츠에 광고를 두지 말라는 게시자 정책 안내). 병합이 push 이벤트라 배포가 저절로 실행되고, 슬롯·제목·이미지 중복 검사는 main 의 이력만 읽는 지금 구조 그대로이며, 열린 초안이 여럿이어도 `history.json` 충돌이 없다 | 닫아서 폐기한 초안의 이력도 남아 그 슬롯·주제는 다시 안 쓴다. 이력의 글이 공개된 글이 아닐 수 있다. 봇 PR 에는 검사가 안 돈다. 대안: 이력을 PR 안에 두기(충돌), 별도 원장 파일(이중 장부), 사람이 PR 대신 이슈로 승인(휴대폰 병합 한 번보다 번거로움) |
| 승인 없는 공개 경로는 레지스트리 스위치 하나(`resume_lock`, 기본 꺼짐)로 잠그고, 규칙은 순수 함수 하나(`publish_lock.lock_errors`)에 두어 검증기·`chance_flow`·Blogger 러너·생성기 가드가 같은 규칙을 읽는다(§4-9, [`PUBLISH_PATHS.md`](./PUBLISH_PATHS.md) 결정 L-1–L-10) | 재개 전에 '승인 없는 공개 경로 0개'를 코드와 시험으로 보장하라는 운영자 결정(2026-11-09). 켜는 것이 T3 이고 꺼짐은 이전과 같아야 한다. 규칙이 한 곳이라 한 군데를 빼도 시험이 잡는다 | 워크플로 밖의 main 직접 push 는 막지 못한다(P5, 정책). 열린 초안 수는 git 으로 세는 근사(닫은 초안도 7일 센다). `chanceblog.yml` 단계 목록은 고치지 않는다 |
| 티스토리·네이버는 어댑터 없이 **초안 패키지(GitHub 이슈) + 운영자 복사 발행** | 공식 자동 게시 수단이 없고(티스토리 API 종료, 네이버 약관) 로그인·세션 자동화는 계정 위험과 약관 위험이 크다. 사람이 읽고 경험·판단을 더한 뒤 올리는 단계가 광고 정책의 '수동 검토·큐레이션'과 방향이 같다 | 운영자가 한 편마다 복사해야 한다(7단계 안팎). 이슈가 쌓이면 새 초안을 멈춘다(3건). 모바일 티스토리 앱에는 HTML 모드가 없어 PC 웹이 필요 |
| 수정 요청은 구조화된 이슈 양식 + 문자 그대로 교체 + PR | 비개발자의 자유 문장 요청을 AI가 해석하면 요청 밖을 고치거나 일부만 읽고 추정할 수 있다(D-14). 양식으로 대상·수정 항목을 고정하고, 가능한 곳은 AI 없이 교체하며, 결과는 기계 검사 후 사람이 병합 | 한 요청은 한 파일만. AI 패치(`layout`, 변경 전이 없는 `text_change`)는 범위만 증명하고 내용의 정확성은 사람이 본다 |
| 품질 측정은 **그림자 모드**(`pipeline/quality_shadow.py`) — 게시·초안 흐름에 연결하지 않는 측정 전용 오프라인 도구 | 운영자 결정 2026-11-09(확인 요청 006 항목 10 답 A): 게시 결과에 영향을 주지 않는 측정부터 한다. 신호를 판정에 쓰면 거의 모든 글이 걸려 게시가 멈추므로(11-04 개선안 §5) 하나의 점수로 합치지 않고 신호를 나눠 내며, 측정 불가는 0 이 아니라 `null` + 이유로 낸다. 네트워크 호출 0, 파일 쓰기는 `--out` 하나 | 연결(보류 승격 등)은 T3 이고 [`QUALITY_SHADOW.md`](./QUALITY_SHADOW.md) §7 의 단계를 따른다. 정의·한계·임계값은 그 문서, 연결 금지는 `tests/test_quality_shadow_guards.py` 가 지킨다 |
