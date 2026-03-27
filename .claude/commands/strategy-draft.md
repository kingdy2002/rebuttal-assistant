전체 리뷰탈 전략을 수립합니다.

$ARGUMENTS: 추가 지시사항 (선택적)

다음을 수행하세요:

1. `python -m rebuttal.cli load-context` 실행하여 현재 컨텍스트 로드
2. workspace/references/patterns_merged.json이 있다면 읽어서 레퍼런스 패턴 참조
3. 모든 concern을 분석하고, 다음을 포함하는 전략을 수립:
   - **overall_approach**: 전체 리뷰탈의 기본 방향과 톤
   - **themes**: 관련 concern들을 묶는 논점 테마들
     - 각 테마에: title, addresses_concerns, key_points, evidence_type, priority
   - **tone_guidance**: 전체적인 어조 가이드
   - **concern_to_theme_map**: 각 concern이 어떤 테마에서 다뤄지는지 매핑
   - critical/major concern은 반드시 포함
4. 전략을 JSON으로 구성하여 workspace/strategy.json에 저장
5. 전략을 읽기 쉬운 형태로 요약하여 보여주세요

**레퍼런스 패턴이 있다면**: 패턴의 구조, 톤, 논증 방식을 참고하여 전략에 반영하세요.

추가 지시: $ARGUMENTS
