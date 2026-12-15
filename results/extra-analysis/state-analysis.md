# 추천 온도에서의 물질 상태 분석

조건 예측 모델이 추천한 온도를, 그 온도에서 플라스크 안 물질이 실제로 액체인지와 대조한다.
녹는점·끓는점은 PubChem 실측값을 우선 쓰고, 실측값이 없는 물질만 EPI Suite 추정값으로 채운다.

## 물성 표

| 물질 | 역할 | 녹는점 °C | 끓는점 °C | 출처 |
|---|---|---|---|---|
| 1-브로모-2-요오도벤젠 | 1단계 아릴 할라이드 | 값 없음 | 값 없음 | PubChem 측정값 |
| 3,4-다이메틸벤젠싸이올 | 1단계 싸이올 | 값 없음 | 값 없음 | PubChem 측정값 |
| 1-브로모-2-[(3,4-다이메틸페닐)싸이오]벤젠 | 1단계 생성물 / 2단계 기질 (브로모) | 값 없음 | 값 없음 | PubChem 측정값 |
| 1-요오도-2-[(3,4-다이메틸페닐)싸이오]벤젠 | 2단계 기질 대안 (아이오도) | 값 없음 | 값 없음 | PubChem 측정값 |
| 피페라진 | 2단계 아민 | 106.0 | 146.0 | PubChem 측정값 |
| 보티옥세틴 (유리염기) | 최종 생성물 | 값 없음 | 값 없음 | PubChem 측정값 |
| 2-프로판올 | 용매 (ASKCOS v1, 1단계) | -88.3 | 82.4 | PubChem 측정값 |
| N,N-다이메틸폼아마이드 | 용매 (ASKCOS v1, 1단계) | -60.7 | 152.8 | PubChem 측정값 |
| 물 | 용매 (ASKCOS v1, 1단계) | 0.0 | 100.0 | PubChem 측정값 |
| 톨루엔 | 용매 (ASKCOS v1·v2, 2단계) | -95.0 | 110.6 | PubChem 측정값 |
| 다이메틸설폭사이드 | 용매 (ASKCOS v1, 2단계) | 18.5 | 189.0 | PubChem 측정값 |
| 1,4-다이옥세인 | 용매 (ASKCOS v1, 2단계) | 11.7 | 101.1 | PubChem 측정값 |
| 2,4,6-트라이메틸피리딘 (콜리딘) | 용매 (ASKCOS v1, 2단계 구리 조건) | -44.5 | 170.4 | PubChem 측정값 |
| 에틸렌 글라이콜 | 첨가제 (ASKCOS v1, 1단계) | -12.7 | 197.5 | PubChem 측정값 |

## 조건별 판정

| 모델 | 단계 | 순위 | 추천 온도 °C | 용매 | 용매 끓는점 °C | 판정 |
|---|---|---|---|---|---|---|
| ASKCOS context_recommender v1 | step1 | 1 | 94.0 | 2-프로판올 | 82.4 | 용매 끓는점 초과 |
| ASKCOS context_recommender v1 | step1 | 2 | 105.0 | N,N-다이메틸폼아마이드 | 152.8 | 문제 없음 |
| ASKCOS context_recommender v1 | step1 | 3 | 78.8 | 물 | 100.0 | 문제 없음 |
| ASKCOS context_recommender v1 | step2 | 1 | 101.5 | 톨루엔 | 110.6 | 용매 끓는점 근처, 피페라진 고체 |
| ASKCOS context_recommender v1 | step2 | 2 | 89.2 | 톨루엔 | 110.6 | 피페라진 고체 |
| ASKCOS context_recommender v1 | step2 | 3 | 104.1 | 1,4-다이옥세인 | 101.1 | 용매 끓는점 초과, 피페라진 고체 |
| ASKCOS context_recommender v1 | step2_iodo | 1 | 185.5 | 2,4,6-트라이메틸피리딘 (콜리딘) | 170.4 | 용매 끓는점 초과, 피페라진 기화 |
| ASKCOS context_recommender v1 | step2_iodo | 2 | 94.5 | 다이메틸설폭사이드 | 189.0 | 피페라진 고체 |
| ASKCOS context_recommender v1 | step2_iodo | 3 | 112.0 | 톨루엔 | 110.6 | 용매 끓는점 초과 |
| ASKCOS context_recommender v2 (FP) | step1 | 1 | 39.7 | 톨루엔 | 110.6 | 문제 없음 |
| ASKCOS context_recommender v2 (FP) | step1 | 2 | 36.5 | 톨루엔 | 110.6 | 문제 없음 |
| ASKCOS context_recommender v2 (FP) | step1 | 3 | 35.8 | 톨루엔 | 110.6 | 문제 없음 |
| ASKCOS context_recommender v2 (FP) | step2 | 1 | 53.9 | 톨루엔 | 110.6 | 피페라진 고체 |
| ASKCOS context_recommender v2 (FP) | step2 | 2 | 65.1 | 톨루엔 | 110.6 | 피페라진 고체 |
| ASKCOS context_recommender v2 (FP) | step2 | 3 | 47.3 | 톨루엔 | 110.6 | 피페라진 고체 |

## 설명

**ASKCOS context_recommender v1 · step1 순위 1 (94.0 °C)**
- 추천 온도 94.0 °C가 2-프로판올의 끓는점 82.4 °C보다 11.6 °C 높다. 상압 플라스크에서는 용매가 끓어 유지할 수 없고, 환류나 가압 반응기가 필요하다.

**ASKCOS context_recommender v1 · step1 순위 2 (105.0 °C)**
- 추천 온도 105.0 °C에서 용매와 반응물 모두 상태 문제가 없다.

**ASKCOS context_recommender v1 · step1 순위 3 (78.8 °C)**
- 추천 온도 78.8 °C에서 용매와 반응물 모두 상태 문제가 없다.

**ASKCOS context_recommender v1 · step2 순위 1 (101.5 °C)**
- 추천 온도 101.5 °C가 톨루엔의 끓는점 110.6 °C에서 9.1 °C 아래라 환류에 가깝다.
- 피페라진은 녹는점이 106.0 °C라 추천 온도 101.5 °C에서 순물질로는 고체다. 용매에 녹는지가 반응 성립의 전제가 된다.

**ASKCOS context_recommender v1 · step2 순위 2 (89.2 °C)**
- 피페라진은 녹는점이 106.0 °C라 추천 온도 89.2 °C에서 순물질로는 고체다. 용매에 녹는지가 반응 성립의 전제가 된다.

**ASKCOS context_recommender v1 · step2 순위 3 (104.1 °C)**
- 추천 온도 104.1 °C가 1,4-다이옥세인의 끓는점 101.1 °C보다 3.0 °C 높다. 상압 플라스크에서는 용매가 끓어 유지할 수 없고, 환류나 가압 반응기가 필요하다.
- 피페라진은 녹는점이 106.0 °C라 추천 온도 104.1 °C에서 순물질로는 고체다. 용매에 녹는지가 반응 성립의 전제가 된다.

**ASKCOS context_recommender v1 · step2_iodo 순위 1 (185.5 °C)**
- 추천 온도 185.5 °C가 2,4,6-트라이메틸피리딘 (콜리딘)의 끓는점 170.4 °C보다 15.1 °C 높다. 상압 플라스크에서는 용매가 끓어 유지할 수 없고, 환류나 가압 반응기가 필요하다.
- 피페라진은 끓는점이 146.0 °C라 추천 온도 185.5 °C에서 기화한다. 밀폐하지 않으면 반응계를 빠져나간다.

**ASKCOS context_recommender v1 · step2_iodo 순위 2 (94.5 °C)**
- 피페라진은 녹는점이 106.0 °C라 추천 온도 94.5 °C에서 순물질로는 고체다. 용매에 녹는지가 반응 성립의 전제가 된다.

**ASKCOS context_recommender v1 · step2_iodo 순위 3 (112.0 °C)**
- 추천 온도 112.0 °C가 톨루엔의 끓는점 110.6 °C보다 1.4 °C 높다. 상압 플라스크에서는 용매가 끓어 유지할 수 없고, 환류나 가압 반응기가 필요하다.

**ASKCOS context_recommender v2 (FP) · step1 순위 1 (39.7 °C)**
- 추천 온도 39.7 °C에서 용매와 반응물 모두 상태 문제가 없다.

**ASKCOS context_recommender v2 (FP) · step1 순위 2 (36.5 °C)**
- 추천 온도 36.5 °C에서 용매와 반응물 모두 상태 문제가 없다.

**ASKCOS context_recommender v2 (FP) · step1 순위 3 (35.8 °C)**
- 추천 온도 35.8 °C에서 용매와 반응물 모두 상태 문제가 없다.

**ASKCOS context_recommender v2 (FP) · step2 순위 1 (53.9 °C)**
- 피페라진은 녹는점이 106.0 °C라 추천 온도 53.9 °C에서 순물질로는 고체다. 용매에 녹는지가 반응 성립의 전제가 된다.

**ASKCOS context_recommender v2 (FP) · step2 순위 2 (65.1 °C)**
- 피페라진은 녹는점이 106.0 °C라 추천 온도 65.1 °C에서 순물질로는 고체다. 용매에 녹는지가 반응 성립의 전제가 된다.

**ASKCOS context_recommender v2 (FP) · step2 순위 3 (47.3 °C)**
- 피페라진은 녹는점이 106.0 °C라 추천 온도 47.3 °C에서 순물질로는 고체다. 용매에 녹는지가 반응 성립의 전제가 된다.
