# thruster_pwm_control

T200 + Basic ESC(BESC30-R3) 4채널 PWM 스러스터 제어용 ROS2(Jazzy) 패키지.
라즈베리파이 5에서 PCA9685(I2C)로 서보 펄스를 만들어 ESC에 준다.
`thruster_control`(CAN/VESC 계열)의 PWM 대응판.

```
keyboard_node ──(std_msgs/Float32MultiArray "thruster_pwm_cmd")──▶ pwm_node ──(I2C)──▶ PCA9685 ──▶ Basic ESC ×4 ──▶ T200
```

## 노드

| 노드 | 역할 |
|------|------|
| `keyboard_node` | 키 입력 → 4채널 명령(-1.0~+1.0) 발행 (텔레옵, 전용 터미널 필요) |
| `pwm_node`      | `thruster_pwm_cmd` 구독 → PCA9685 채널별 펄스폭 출력 |

**명령 → 펄스폭**: `-1.0 ~ 0.0 ~ +1.0` → `us_min ~ us_mid ~ us_max` (기본 1100~1500~1900µs).
`max_cmd`(기본 0.5)로 클램프되어 실제 출력은 1300~1700µs 범위.
시작 시 전 채널 중립(아밍), 종료 시 중립 후 출력 off.

## 배선

- Pi 5: 핀1(3.3V)→VCC, 핀3→SDA, 핀5→SCL, 핀6→GND (I2C 버스 1, 주소 0x40)
- ESC 신호선 → PCA9685 채널 **2 / 4 / 6 / 8** (신호 GND 공통 필수)
- V+ 단자는 사용 안 함 (ESC 전원은 배터리 직결)

## 파라미터 (`config/thruster_pwm_params.yaml`)

| 파라미터 | 노드 | 기본값 | 설명 |
|----------|------|--------|------|
| `i2c_bus` / `i2c_addr` | pwm | `1` / `64`(0x40) | PCA9685 위치 |
| `pwm_freq`  | pwm | `200` | 200Hz → 1틱 ≈ 1.2µs (50Hz는 4.9µs) |
| `channels`  | pwm | `[2,4,6,8]` | PCA9685 채널 (명령 벡터 순서와 동일) |
| `us_min/us_mid/us_max` | pwm | `1100/1500/1900` | 펄스폭 매핑 |
| `max_cmd`   | pwm | `0.5` | 안전 클램프 |
| `cmd`       | kbd | `0.15` | 키당 세기 (1500±60µs) |
| `cmd_step`  | kbd | `0.05` | +/- 키 증감량 |

## 실행

```bash
cd ~/ros2_ws && source install/setup.bash

# 1) PWM 노드 (launch) — 시작하면 ESC 아밍음 확인
ros2 launch thruster_pwm_control thruster_pwm.launch.py

# 2) 키보드 텔레옵 (별도 터미널)
ros2 run thruster_pwm_control keyboard_node
```

## 키 매핑

```
w:전체 정방향   x:전체 역방향
q:yaw +        e:yaw -        (토크 부호 ch2·ch8=+, ch4·ch6=− 기준)
1~4:스러스터 단독 (ch2/ch4/ch6/ch8)
+/-:세기 증감   s:정지   z:종료
```

## 참고 (캘리브레이션 실측, `~/dynamixel/CALIBRATION.md`)

- 데드존 ≈ 1475~1525µs — `cmd=0.15`(±60µs)는 시동점(정 ≈1529)을 겨우 넘는 저속
- 역추력 ≈ 정추력의 60% (같은 Δµs 기준)
- 정방향 모터 매칭은 항등(보정 불필요), 역방향만 −2~−4µs 편차
- ⚠️ T200은 수냉 설계 — 공기 중 구동은 저출력·단시간만. 첫 테스트는 프로펠러 제거.
