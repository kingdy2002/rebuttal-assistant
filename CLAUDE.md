# Rebuttal Assistant

ML 학회 리뷰탈 작성 도우미. OpenReview 기반 학회(NeurIPS, ICLR, ICML) 대상.

## 환경
```bash
conda activate rebuttal
```

## Python CLI
```bash
python -m rebuttal.cli <command> [args]
```

## 워크플로우
1. `/paper-parse <pdf>` — 논문 PDF 파싱
2. `/review-fetch <url>` — OpenReview 리뷰 가져오기
3. `/review-analyze` — concern 추출 및 분류
4. `/strategy-draft` → `/strategy-evaluate` → `/strategy-improve` — 전략 수립 사이클
5. `/experiment-plan` — 실험 계획 (필요시)
6. `/response-draft <R_id> <W/Q_id>` → `/response-evaluate` → `/response-improve` — 응답 작성 사이클
7. `/debate <R_id> <W/Q_id>` — 리뷰어 시점 토론으로 품질 검증
8. `/completeness-check` — 전체 커버리지 확인
9. `/response-format` — 최종 OpenReview 포맷 출력

## 구조
- `workspace/concerns/{R_id}/{W/Q_id}.json` — 리뷰어별 × 포인트별 concern
- `workspace/responses/{R_id}/{W/Q_id}.md` — 리뷰어별 × 포인트별 응답
- `workspace/strategy.json` — 전략 (version 관리)
- `workspace/references/` — 레퍼런스 패턴

## 규칙
- concern status: not_started → drafted → evaluated → improved → finalized
- 전략 변경 시 response의 strategy_version을 체크하여 stale 여부 감지
- 모든 명령어에 추가 텍스트 지시 전달 가능
- 응답 작성 시 레퍼런스 패턴(있으면) 자동 참조
