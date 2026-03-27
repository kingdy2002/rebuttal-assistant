리뷰어 시점 에이전트와 토론하여 응답 품질을 검증합니다.

$ARGUMENTS 형식: <reviewer_id> <concern_id> [추가 지시]
예: R1 W2 특히 실험 관련 반론에 집중

다음을 수행하세요:

1. workspace/concerns/{reviewer_id}/{concern_id}.json 읽기 (원래 리뷰 내용)
2. workspace/responses/{reviewer_id}/{concern_id}.md 읽기 (현재 응답)
3. workspace/paper.json에서 관련 섹션 읽기
4. workspace/reviews/{reviewer_id}.json 읽기 (리뷰어의 전체 리뷰 맥락)

다음 두 역할로 2-3 라운드 토론을 수행하세요:

**🔴 리뷰어 역할** (비판적, 까다로움):
- 원래 리뷰어의 관점과 전문성을 대변
- 응답이 실제로 concern을 해소하는지 비판적으로 검토
- "이 설명만으로는 부족하다", "구체적 수치가 없다" 등 날카로운 후속 질문
- 리뷰어의 다른 weakness/question과의 일관성도 고려

**🟢 저자 역할** (설득적, 근거 기반):
- 논문의 내용과 결과를 정확히 인용하며 방어
- 리뷰어의 후속 질문에 구체적으로 답변
- 필요시 추가 실험이나 분석 제안

토론 형식:
```
[리뷰어] ...
[저자] ...
[리뷰어] ...
[저자] ...
```

토론 후 정리:
- **드러난 약점**: 응답에서 보완이 필요한 부분
- **개선 제안**: 구체적으로 어떻게 고칠지
- **강점**: 응답에서 잘 된 부분

결과를 workspace/debates/{reviewer_id}_{concern_id}_debate.json에 저장:
```json
{
  "rounds": [...],
  "weaknesses_found": [...],
  "improvement_suggestions": [...],
  "strengths": [...]
}
```

추가 지시: $ARGUMENTS에서 reviewer_id, concern_id 이후 텍스트
