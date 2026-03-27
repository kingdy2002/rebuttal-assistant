리뷰를 분석하여 concern을 추출하고 분류합니다.

$ARGUMENTS: 추가 지시사항 (선택적)

다음을 수행하세요:

1. `python -m rebuttal.cli extract-concerns-cmd` 실행하여 구조적 추출
2. workspace/concerns/ 디렉토리의 모든 concern JSON 파일을 읽기
3. workspace/paper.json 을 읽어 논문 내용 참조
4. 각 concern에 대해 다음을 분류하고 JSON 파일을 업데이트:
   - **category**: novelty, soundness, clarity, experiment, comparison, theory, writing, reproducibility, other
   - **severity**: critical (반드시 대응), major (강하게 대응 권장), minor (대응하면 좋음), clarification (오해 해소)
   - **paraphrased**: 핵심을 한 문장으로 요약
   - **related_paper_sections**: 관련된 논문 섹션
   - **cross_reviewer_links**: 다른 리뷰어의 유사 concern ID
5. workspace/concerns/shared_concerns.json에 리뷰어 간 공통 우려사항 그룹 저장
6. 분석 결과를 테이블 형태로 요약하여 보여주세요

추가 지시: $ARGUMENTS
