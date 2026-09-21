#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
keyboard_node
키보드 입력을 받아 4채널 스러스터 명령(Float32MultiArray, -1.0~+1.0)을 발행하는 텔레옵 노드.
Enter 없이 키를 누르는 즉시 반응 (raw tty). 전용 터미널에서 `ros2 run` 으로 실행할 것.

채널 순서는 pwm_node 의 channels 파라미터와 동일 (기본 [2, 4, 6, 8]).
yaw 믹싱은 캘리브레이션 실측 토크 부호(ch2·ch8=+, ch4·ch6=−) 기준.
"""

import select
import sys
import termios
import tty

import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32MultiArray

ESC = '\x1b'


class KeyboardNode(Node):

    def __init__(self):
        super().__init__('keyboard_node')

        self.cmd = self.declare_parameter('cmd', 0.15).value
        self.cmd_step = self.declare_parameter('cmd_step', 0.05).value
        self.num_thrusters = self.declare_parameter('num_thrusters', 4).value
        cmd_topic = self.declare_parameter('cmd_topic', 'thruster_pwm_cmd').value

        self.publisher = self.create_publisher(Float32MultiArray, cmd_topic, 10)

    def _mixes(self):
        """키 -> 4채널(2,4,6,8) 명령 벡터. 토크 부호: ch2·ch8=+, ch4·ch6=−."""
        c = self.cmd
        return {
            'w': [c, c, c, c],          # all forward (쌍 상쇄 -> 순 토크 ~0)
            'x': [-c, -c, -c, -c],      # all reverse
            'q': [c, -c, -c, c],        # yaw + (ch2·ch8 정방향, ch4·ch6 역방향)
            'e': [-c, c, c, -c],        # yaw -
            '1': [c, 0.0, 0.0, 0.0],    # ch2 단독 (테스트)
            '2': [0.0, c, 0.0, 0.0],    # ch4 단독
            '3': [0.0, 0.0, c, 0.0],    # ch6 단독
            '4': [0.0, 0.0, 0.0, c],    # ch8 단독
            's': [0.0] * self.num_thrusters,   # stop
            ' ': [0.0] * self.num_thrusters,   # space = stop
        }

    def publish_thrusters(self, values, label=''):
        msg = Float32MultiArray()
        msg.data = [float(v) for v in values]
        self.publisher.publish(msg)
        vec = ' '.join(f'{v:+.2f}' for v in values)
        print(f'\r  [{vec}] {label}          ', end='', flush=True)

    def run(self):
        print('\n===== THRUSTER PWM TELEOP (ch 2/4/6/8) =====')
        print('w : all forward   x : all reverse')
        print('q : yaw +         e : yaw -')
        print('1~4 : 스러스터 단독 (ch2/ch4/ch6/ch8)')
        print('+ : 세기 증가     - : 세기 감소')
        print('s 또는 space : stop    z 또는 ESC : quit (정지 후 종료)')
        print('  * Enter 필요 없음 — 누르는 즉시 반응')
        print('=============================================\n')

        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        tty.setcbreak(fd)
        try:
            while True:
                r, _, _ = select.select([sys.stdin], [], [], 0.1)
                if not r:
                    continue
                key = sys.stdin.read(1)

                if key in ('z', ESC):
                    self.publish_thrusters(
                        [0.0] * self.num_thrusters, 'STOP & QUIT')
                    break

                if key in ('+', '='):
                    self.cmd = min(1.0, self.cmd + self.cmd_step)
                    print(f'\r  세기: {self.cmd:.2f}          ',
                          end='', flush=True)
                    continue
                if key == '-':
                    self.cmd = max(0.0, self.cmd - self.cmd_step)
                    print(f'\r  세기: {self.cmd:.2f}          ',
                          end='', flush=True)
                    continue

                cmd = self._mixes().get(key)
                if cmd is None:
                    continue

                self.publish_thrusters(cmd, f'({key}, cmd={self.cmd:.2f})')
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
            print()


def main(args=None):
    rclpy.init(args=args)
    node = KeyboardNode()
    try:
        node.run()
    except (KeyboardInterrupt, EOFError):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
