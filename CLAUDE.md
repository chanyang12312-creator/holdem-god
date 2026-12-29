# 홀덤의 신 — 작업 규칙 (꼭 먼저 읽기)

여러 세션이 이 저장소를 동시에 고칩니다. 예전 파일을 바탕으로 작업해서 올리면 다른 세션이 넣은 기능이 통째로 사라집니다(지금까지 세 번 발생).

## 작업 시작 전
1. `git fetch origin && git reset --hard origin/main` (또는 `git pull --rebase`)으로 **최신 main**을 받은 뒤 시작하세요.
2. 예전에 복사해 둔 `public/index.html`이나 `public/quiz/*`를 통째로 덮어쓰지 마세요. 필요한 부분만 고치세요.

## 올리기(push) 전
1. 다시 `git fetch origin` 하고, `git log HEAD..origin/main`에 새 커밋이 있으면 **rebase 또는 merge로 합친 뒤** 올리세요. 강제 푸시(`--force`) 금지.
2. 아래 기능이 그대로 있는지 확인하세요(하나라도 빠졌으면 덮어쓴 것):
   - `CHIP_SKINS`, 꾸미기(테마 5개·칩 스킨)
   - `betPad`(칩 베팅), `SND.chip`(찹 소리), `STEP_PX = 3`(칩 막대)
   - `quitask`, `leaveask`(나가기 확인, 5분 지나면 탈락)
   - `data-oa="rebuy"`(온라인 리바인), `function resave`(온라인 복기)
   - `realDecide`(실전파 봇), 문제 3기준 탭(`evS`·`evR`)
   - `saveMistake`(내 실수 문제), `appV`(버전 확인), 온라인 10인(`setNP`, `pos10`)
3. 문제 묶음: `public/quiz/`는 플랍 이후 2,912개(쉽게 440·보통 1,438·어렵게 1,034; 2026-12-20에 id가 m으로 시작하는 1,000개 추가 — 실전파·학습 봇 두 기준 정답이 같고 차이가 오차×2+빅블라인드×0.1 이상인 것만), `public/pf/`는 프리플랍 연습 2,594개(솔버 기준, 장면별: 먼저 레이즈 513·빅블라인드 방어 337·레이즈 받았을 때 870·올인 받았을 때 253·1:1 621; 2026-12-20에 id가 n으로 시작하는 1,000개 추가). 만드는 스크립트 `tools/build_pf.py`. 바꾸려면 사용자에게 먼저 물어보세요.
4. 자가 학습: `public/ai/self.json`은 6시간마다 GitHub 작업(`.github/workflows/train.yml`, `tools/train/train.js`)이 자동으로 고칩니다. 손으로 고치거나 지우지 마세요. 난이도 `self`는 초고수(`LEVELS.god`) + 이 파일의 숫자(남은 인원 2~10명별)입니다. AI 숫자 손잡이 이름(mOpen 등)을 바꾸면 학습기 목록도 같이 바꾸세요.
5. 카드 그림: `public/cards/*.webp`(52장, 이름은 숫자+무늬 C·D·H·S, 예: KH). 출처: Vector Playing Cards(Byron Knoll, 퍼블릭 도메인; github.com/notpeter/Vector-Playing-Cards). 꾸미기 → 카드 → 클래식에서 씀(`clName`).

## 사용자 관련
- 답변은 항상 한국어, 어려운 용어는 쉽게 풀어서.
- 질문하면 먼저 답하고, 기능·화면·AI 방향은 임의로 만들지 말고 먼저 물어보기.
