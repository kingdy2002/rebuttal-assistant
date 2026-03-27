OpenReview에서 리뷰를 가져옵니다.

$ARGUMENTS 형식: <openreview_url_or_json_path>

다음을 수행하세요:

1. URL인 경우: `python -m rebuttal.cli fetch-reviews-cmd <url>` 실행
   JSON 파일인 경우: `python -m rebuttal.cli load-reviews <json_path>` 실행
2. workspace/reviews/ 디렉토리에 리뷰어별 파일이 생성되었는지 확인
3. 각 리뷰의 weaknesses, questions 개수를 요약해서 보여주세요
