잘 작성된 리뷰탈을 레퍼런스로 등록하고 답변 패턴을 추출합니다.

$ARGUMENTS 형식: <file_path> [설명]
예: good_rebuttal.txt ICLR 2025 accept된 논문의 리뷰탈

다음을 수행하세요:

1. `python -m rebuttal.cli import-reference $ARGUMENTS` 실행하여 파일 임포트
2. workspace/references/에 생성된 ref JSON 파일 읽기
3. 해당 리뷰탈의 raw_text를 분석하여 다음 패턴을 추출:

**구조 패턴 (structure_patterns)**:
- 응답의 전체 구조 (예: "감사 → concern 인용 → 반박 → 증거 → 마무리")
- 섹션 간 전환 방식

**톤 패턴 (tone_patterns)**:
- 전체적인 어조 스타일
- 리뷰어 호칭 방식
- 동의/반박 시 표현 방식

**논증 패턴 (argument_patterns)**:
- 반박 시 사용하는 논증 구조
- 증거 제시 방식
- 약점 인정 후 전환하는 방식

**형식 패턴 (format_patterns)**:
- 마크다운 사용 방식
- 볼드/이탤릭 활용
- 리스트/번호 매기기 패턴

**대표 발췌문 (example_excerpts)**:
- 특히 잘 쓴 부분 3-5개 발췌

4. 추출된 패턴을 ref JSON 파일의 patterns 필드에 저장
5. 모든 활성 레퍼런스의 패턴을 통합하여 workspace/references/patterns_merged.json 업데이트:
   - merged_guidelines: 모든 패턴을 종합한 가이드라인 텍스트 작성

추가 지시: $ARGUMENTS에서 file_path 이후 텍스트
