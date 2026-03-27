전체 리뷰탈 파이프라인을 대화형으로 실행합니다.

$ARGUMENTS 형식: <paper_pdf> <reviews_source> [추가 지시]
- reviews_source: OpenReview URL 또는 로컬 JSON 파일 경로

다음 순서로 진행합니다. 각 단계 완료 후 결과를 보여주고 사용자의 확인을 받은 뒤 다음 단계로 넘어갑니다:

**Step 1: 논문 파싱**
/paper-parse <paper_pdf>

**Step 2: 리뷰 가져오기**
/review-fetch <reviews_source>

**Step 3: 리뷰 분석**
/review-analyze

**Step 4: 전략 수립**
/strategy-draft
→ 사용자 피드백 반영: /strategy-evaluate → /strategy-improve (필요시 반복)

**Step 5: 실험 계획** (필요한 경우)
/experiment-plan

**Step 6: 응답 작성** (리뷰어별)
각 리뷰어에 대해: /response-draft-all <R_id>
→ 사용자 피드백: /debate, /response-evaluate, /response-improve (필요시)

**Step 7: 최종 검토**
/completeness-check
/tone-check
/wordcount

**Step 8: 최종 포맷**
/response-format

추가 지시: $ARGUMENTS에서 paper_pdf, reviews_source 이후 텍스트
