전략 평가 결과를 바탕으로 전략을 개선합니다.

$ARGUMENTS: 추가 지시사항 (선택적)

다음을 수행하세요:

1. workspace/strategy.json 읽기 (현재 전략)
2. workspace/strategy_eval.json 읽기 (평가 결과)
3. workspace/concerns/ 의 모든 concern 읽기
4. 평가에서 지적된 gaps와 suggestions를 반영하여 전략 개선:
   - 누락된 concern 대응 추가
   - 약한 논증 강화
   - 테마 재구성 (필요시)
   - 우선순위 재조정
5. version을 +1 증가시키고 workspace/strategy.json 업데이트
6. 이전 버전은 workspace/versions/에 자동 백업됨
7. 변경 사항을 요약하여 보여주세요

추가 지시: $ARGUMENTS
