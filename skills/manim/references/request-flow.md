# Manim으로 요청 흐름 설명하기

이 예시는 클라이언트에서 서버로 이동하는 요청을 약 3초 분량의 영상으로 보여줍니다. 수식, 음성, 외부 자산 없이 장면과 움직임을 먼저 검수할 수 있습니다.

## 장면

작업 폴더에 다음 내용을 `scene.py`로 저장합니다.

```python
from manim import Arrow, BLUE, Create, Dot, FadeIn, LEFT, RIGHT, Scene, Text, VGroup


class RequestFlow(Scene):
    def construct(self):
        client = Text("Client", font_size=36).shift(3 * LEFT)
        server = Text("Server", font_size=36).shift(3 * RIGHT)
        labels = VGroup(client, server)
        direction = Arrow(client.get_right(), server.get_left(), buff=0.4)
        request = Dot(direction.get_start(), color=BLUE)

        self.play(FadeIn(labels), Create(direction), run_time=1)
        self.add(request)
        self.play(request.animate.move_to(direction.get_end()), run_time=1)
        self.wait(1)
```

현재 프로젝트의 Python 환경에서 낮은 해상도로 미리 보고, 최종 출력은 별도 폴더에 렌더합니다.

```text
python -m manim -ql --media_dir out/manim-preview scene.py RequestFlow
python -m manim -qh --media_dir out/manim-final scene.py RequestFlow
```

출력 경로는 Manim 로그에서 확인합니다. 영상의 시작·중간·끝을 재생해 Client와 Server의 위치, 화살표 방향, 점의 출발과 도착을 확인합니다. 한글을 쓰는 실제 작업에서는 설치된 한글 폰트로 표본을 렌더합니다. 프레임 레이트나 길이 요구가 있으면 기존 ffprobe 또는 영상 플레이어로 확인합니다.

[Manim 빠른 시작](https://docs.manim.community/en/stable/tutorials/quickstart.html) · [텍스트와 수식](https://docs.manim.community/en/stable/guides/using_text.html)
