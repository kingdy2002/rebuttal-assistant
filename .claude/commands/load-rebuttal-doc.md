리뷰탈 .docx 문서를 로드합니다. 리뷰 원문 + 리뷰탈 초안이 포함된 문서를 파싱합니다.

$ARGUMENTS 형식: <docx_path>

다음을 수행하세요:

1. `python -m rebuttal.cli load-rebuttal-doc $ARGUMENTS` 실행
2. 파싱 결과 확인:
   - 각 리뷰어별 weakness, question 개수
   - 로드된 리뷰탈 초안 개수
3. workspace/concerns/ 와 workspace/responses/ 확인하여 파싱이 올바른지 검증
4. 파싱이 불완전한 경우 수동으로 concern 파일을 수정하거나 추가

참고: .docx 문서에서 "Reviewer 1", "Reviewer 2" 등의 헤딩으로 리뷰어를 구분하고,
"Weaknesses", "Questions" 등의 헤딩으로 섹션을 구분합니다.
"Response", "Reply", "답변" 등의 마커로 리뷰탈 초안을 감지합니다.
