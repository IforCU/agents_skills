# Minimal composition

A 2-second, 640x360 title card used to check the toolchain end to end. Save it as `index.html` in a project created by `init`, replacing the scaffold, then run `lint`, `check`, and `render` as in the main skill. The GSAP URL is the one the scaffold uses at the pinned version; replace it with an approved local copy if external requests are not allowed.

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=640, height=360" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * { margin: 0; padding: 0; box-sizing: border-box; }
      html, body { width: 640px; height: 360px; overflow: hidden; background: #101820; }
      #root { width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; }
      #title { color: #f2f2f2; font: 600 48px sans-serif; }
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="2" data-width="640" data-height="360">
      <h1 id="title" class="clip" data-start="0" data-duration="2">Title card</h1>
    </div>
    <script>
      const tl = gsap.timeline({ paused: true });
      tl.fromTo("#title", { opacity: 0.2, y: 20 }, { opacity: 1, y: 0, duration: 0.6, ease: "power2.out" }, 0);
      window.__timelines["main"] = tl;
      tl.seek(0);
    </script>
  </body>
</html>
```

Expected: `lint` reports 0 errors, `render --fps 24` produces 48 frames at 640x360 for 2.0 seconds. `check` may warn that the closing line is on screen briefly. For real work, hold the final line longer and keep text on screen at frame 0.
