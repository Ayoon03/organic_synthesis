# PM6 전하 분포로 본 반응 자리

계산: MOPAC 23.2.6, PM6 PRECISE CHARGE=0.
RDKit ETKDGv3 (시드 20261215) + MMFF 최적화 구조를 MOPAC이 PM6로 다시 최적화.

전하는 PM6 수준의 계산값이다. 실험으로 잰 값이 아니고, 반쪽 경험적 방법이라 절대값보다 같은 분자 안에서의 대소 비교에 쓴다.

## 핵심 대조

- 1-브로모-2-아이오도벤젠에서 C–I 결합의 탄소는 -0.056, C–Br 결합의 탄소는 +0.042이다. 부분 양전하는 브로민 쪽 탄소가 더 크다.
- 보티옥세틴에서 아릴화된 질소는 -0.309, 남은 N–H 질소는 -0.388이다. 음전하는 남은 N–H 쪽이 0.079 더 크다.
- 자유 피페라진의 두 질소는 -0.421와 -0.421로 같다. 아릴화 전에는 전자적으로도 구별되지 않는다.
- 싸이올의 황은 -0.192이고, 결합을 이룬 뒤 싸이오에터의 황은 -0.008이다.

## 1-브로모-2-아이오도벤젠

1단계에서 어느 탄소-할로겐 결합이 먼저 끊어지는가를 보려고 계산했다.

| 자리 | 원소 | PM6 전하 |
|---|---|---|
| Br | Br | -0.074 |
| C-Br 결합의 탄소 | C | +0.042 |
| I | I | -0.031 |
| C-I 결합의 탄소 | C | -0.056 |

HOMO -9.59 eV, LUMO -1.16 eV, 생성열 44.71 kcal/mol.

입력 `results/extra-analysis/mopac/bromoiodobenzene.mop`, 출력 `results/extra-analysis/mopac/bromoiodobenzene.out`.

## 2,4-다이메틸벤젠싸이올

친핵체인 황이 얼마나 음전하를 띠는가를 보려고 계산했다.

| 자리 | 원소 | PM6 전하 |
|---|---|---|
| S | S | -0.192 |
| C-S 결합의 탄소 | C | -0.148 |

HOMO -8.39 eV, LUMO 0.20 eV, 생성열 4.35 kcal/mol.

입력 `results/extra-analysis/mopac/thiol.mop`, 출력 `results/extra-analysis/mopac/thiol.out`.

## 1-브로모-2-[(2,4-다이메틸페닐)싸이오]벤젠

2단계 기질의 C-Br 자리 전하를 보려고 계산했다.

| 자리 | 원소 | PM6 전하 |
|---|---|---|
| S | S | -0.008 |
| C-S 결합의 탄소 | C | -0.210 |
| Br | Br | -0.092 |
| C-Br 결합의 탄소 | C | +0.031 |

HOMO -8.55 eV, LUMO -0.37 eV, 생성열 37.41 kcal/mol.

입력 `results/extra-analysis/mopac/step2_substrate.mop`, 출력 `results/extra-analysis/mopac/step2_substrate.out`.

## 피페라진

아릴화 전 두 질소는 전자적으로도 같은가를 보려고 계산했다.

| 자리 | 원소 | PM6 전하 |
|---|---|---|
| N (N-H) | N | -0.421 |
| N (N-H) | N | -0.421 |

HOMO -8.85 eV, LUMO 2.93 eV, 생성열 5.17 kcal/mol.

입력 `results/extra-analysis/mopac/piperazine.mop`, 출력 `results/extra-analysis/mopac/piperazine.out`.

## 보티옥세틴

아릴화된 질소와 남은 N-H 질소 중 어느 쪽이 더 친핵적인가를 보려고 계산했다.

| 자리 | 원소 | PM6 전하 |
|---|---|---|
| S | S | -0.031 |
| C-S 결합의 탄소 | C | -0.194 |
| N (아릴 결합) | N | -0.309 |
| N (N-H) | N | -0.388 |

HOMO -8.21 eV, LUMO -0.04 eV, 생성열 37.64 kcal/mol.

입력 `results/extra-analysis/mopac/vortioxetine.mop`, 출력 `results/extra-analysis/mopac/vortioxetine.out`.
