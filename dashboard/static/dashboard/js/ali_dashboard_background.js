"use strict";

document.addEventListener("DOMContentLoaded", function () {
    const canvas = document.getElementById("aliDashboardBackground");
    if (!canvas) return;

    const ctx = canvas.getContext("2d", { alpha: true });
    if (!ctx) return;

    const reducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
    ).matches;

    const palette = [
        [37, 99, 235], [6, 182, 212], [124, 58, 237],
        [217, 70, 239], [236, 72, 153], [16, 185, 129],
        [245, 158, 11]
    ];

    let width = 0;
    let height = 0;
    let dots = [];
    let stars = [];
    let comets = [];
    let frameId = null;
    let lastTime = 0;

    const pointer = { x: -999, y: -999, active: false };

    function random(min, max) {
        return Math.random() * (max - min) + min;
    }

    function color(value, alpha) {
        return `rgba(${value[0]},${value[1]},${value[2]},${alpha})`;
    }

    function pickColor() {
        return palette[Math.floor(Math.random() * palette.length)];
    }

    function makeDot() {
        return {
            x: random(0, width), y: random(0, height),
            vx: random(-0.42, 0.42), vy: random(-0.36, 0.36),
            radius: random(1.1, 2.8), hue: pickColor(),
            pulse: random(0, Math.PI * 2)
        };
    }

    function makeStar() {
        return {
            x: random(0, width), y: random(0, height),
            size: random(1.4, 4), hue: pickColor(),
            phase: random(0, Math.PI * 2), drift: random(.025, .1)
        };
    }

    function makeComet() {
        const left = Math.random() > .25;
        return {
            x: left ? random(-160, width * .35) : random(width * .65, width + 160),
            y: random(-60, height * .5),
            vx: left ? random(4.8, 7.4) : random(-7.4, -4.8),
            vy: random(2, 3.6), length: random(70, 145),
            life: 1, hue: pickColor()
        };
    }

    function rebuild() {
        const area = width * height;
        const dotCount = reducedMotion
            ? 18
            : Math.min(78, Math.max(34, Math.round(area / 22000)));
        const starCount = reducedMotion
            ? 15
            : Math.min(65, Math.max(28, Math.round(area / 27000)));

        dots = Array.from({ length: dotCount }, makeDot);
        stars = Array.from({ length: starCount }, makeStar);
        comets = [];
    }

    function resize() {
        width = window.innerWidth;
        height = window.innerHeight;
        const ratio = Math.min(window.devicePixelRatio || 1, 1.7);

        canvas.width = Math.round(width * ratio);
        canvas.height = Math.round(height * ratio);
        canvas.style.width = width + "px";
        canvas.style.height = height + "px";
        ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
        rebuild();
    }

    function glow(x, y, radius, hue, alpha) {
        const gradient = ctx.createRadialGradient(x, y, 0, x, y, radius);
        gradient.addColorStop(0, color(hue, alpha));
        gradient.addColorStop(1, color(hue, 0));
        ctx.fillStyle = gradient;
        ctx.beginPath();
        ctx.arc(x, y, radius, 0, Math.PI * 2);
        ctx.fill();
    }

    function drawStar(star) {
        star.phase += reducedMotion ? .003 : .028;
        star.y += reducedMotion ? 0 : star.drift;
        if (star.y > height + 10) {
            star.y = -10;
            star.x = random(0, width);
        }

        const alpha = .45 + Math.sin(star.phase) * .3;
        const size = star.size * (.9 + Math.sin(star.phase) * .12);

        ctx.save();
        ctx.translate(star.x, star.y);
        ctx.rotate(star.phase * .08);
        ctx.fillStyle = color(star.hue, alpha);
        ctx.shadowColor = color(star.hue, .9);
        ctx.shadowBlur = size * 4;
        ctx.beginPath();
        ctx.moveTo(0, -size * 2.1);
        ctx.lineTo(size * .42, -size * .42);
        ctx.lineTo(size * 2.1, 0);
        ctx.lineTo(size * .42, size * .42);
        ctx.lineTo(0, size * 2.1);
        ctx.lineTo(-size * .42, size * .42);
        ctx.lineTo(-size * 2.1, 0);
        ctx.lineTo(-size * .42, -size * .42);
        ctx.closePath();
        ctx.fill();
        ctx.restore();
    }

    function moveDot(dot, speed) {
        dot.pulse += .03 * speed;
        dot.x += dot.vx * speed;
        dot.y += dot.vy * speed;

        if (dot.x < -20) dot.x = width + 20;
        if (dot.x > width + 20) dot.x = -20;
        if (dot.y < -20) dot.y = height + 20;
        if (dot.y > height + 20) dot.y = -20;

        if (pointer.active) {
            const dx = dot.x - pointer.x;
            const dy = dot.y - pointer.y;
            const square = dx * dx + dy * dy;
            if (square > 1 && square < 19000) {
                const distance = Math.sqrt(square);
                const force = (19000 - square) / 19000;
                dot.x += (dx / distance) * force * .85;
                dot.y += (dy / distance) * force * .85;
            }
        }
    }

    function drawDot(dot) {
        glow(dot.x, dot.y, dot.radius * 7, dot.hue, .18);
        ctx.fillStyle = color(dot.hue, .7 + Math.sin(dot.pulse) * .22);
        ctx.beginPath();
        ctx.arc(dot.x, dot.y, dot.radius, 0, Math.PI * 2);
        ctx.fill();
    }

    function drawConnections() {
        const limit = Math.min(150, Math.max(108, width / 11));
        const squareLimit = limit * limit;

        for (let i = 0; i < dots.length; i += 1) {
            for (let j = i + 1; j < dots.length; j += 1) {
                const dx = dots[i].x - dots[j].x;
                const dy = dots[i].y - dots[j].y;
                const square = dx * dx + dy * dy;
                if (square > squareLimit) continue;

                const alpha = (1 - Math.sqrt(square) / limit) * .36;
                const gradient = ctx.createLinearGradient(
                    dots[i].x, dots[i].y, dots[j].x, dots[j].y
                );
                gradient.addColorStop(0, color(dots[i].hue, alpha));
                gradient.addColorStop(1, color(dots[j].hue, alpha));
                ctx.strokeStyle = gradient;
                ctx.lineWidth = .8;
                ctx.beginPath();
                ctx.moveTo(dots[i].x, dots[i].y);
                ctx.lineTo(dots[j].x, dots[j].y);
                ctx.stroke();
            }
        }
    }

    function drawWave(time, baseY, amplitude, hue, direction) {
        ctx.save();
        ctx.shadowColor = color(hue, .75);
        ctx.shadowBlur = 9;

        for (let layer = 0; layer < 4; layer += 1) {
            ctx.beginPath();
            for (let x = -20; x <= width + 20; x += 12) {
                const phase = x * .008 * direction +
                    time * .00055 * direction + layer * .62;
                const y = baseY + Math.sin(phase) * amplitude +
                    Math.cos(phase * .47) * amplitude * .34 + layer * 7;
                if (x === -20) ctx.moveTo(x, y);
                else ctx.lineTo(x, y);
            }
            ctx.strokeStyle = color(hue, .2 - layer * .035);
            ctx.lineWidth = 1.1;
            ctx.stroke();
        }
        ctx.restore();
    }

    function drawComet(comet, speed) {
        comet.x += comet.vx * speed;
        comet.y += comet.vy * speed;
        comet.life -= .006 * speed;

        const velocity = Math.hypot(comet.vx, comet.vy);
        const tailX = comet.x - (comet.vx / velocity) * comet.length;
        const tailY = comet.y - (comet.vy / velocity) * comet.length;
        const gradient = ctx.createLinearGradient(tailX, tailY, comet.x, comet.y);
        gradient.addColorStop(0, color(comet.hue, 0));
        gradient.addColorStop(.75, color(comet.hue, .34 * comet.life));
        gradient.addColorStop(1, color(comet.hue, .95 * comet.life));

        ctx.save();
        ctx.strokeStyle = gradient;
        ctx.lineWidth = 1.8;
        ctx.shadowColor = color(comet.hue, .9);
        ctx.shadowBlur = 11;
        ctx.beginPath();
        ctx.moveTo(tailX, tailY);
        ctx.lineTo(comet.x, comet.y);
        ctx.stroke();
        ctx.restore();
        glow(comet.x, comet.y, 12, comet.hue, .55 * comet.life);
    }

    function animate(time) {
        const elapsed = lastTime ? Math.min(34, time - lastTime) : 16.67;
        const speed = reducedMotion ? .08 : elapsed / 16.67;
        lastTime = time;

        ctx.clearRect(0, 0, width, height);
        drawWave(time, height * .3, 42, palette[1], 1);
        drawWave(time, height * .72, 58, palette[3], -1);
        stars.forEach(drawStar);
        dots.forEach(dot => moveDot(dot, speed));
        drawConnections();
        dots.forEach(drawDot);

        if (!reducedMotion && comets.length < 3 && Math.random() < .006) {
            comets.push(makeComet());
        }
        comets.forEach(comet => drawComet(comet, speed));
        comets = comets.filter(comet =>
            comet.life > 0 && comet.x > -260 &&
            comet.x < width + 260 && comet.y < height + 220
        );

        frameId = window.requestAnimationFrame(animate);
    }

    window.addEventListener("resize", resize, { passive: true });
    window.addEventListener("pointermove", function (event) {
        pointer.x = event.clientX;
        pointer.y = event.clientY;
        pointer.active = true;
    }, { passive: true });
    document.addEventListener("pointerleave", () => {
        pointer.active = false;
    });
    document.addEventListener("visibilitychange", function () {
        if (document.hidden && frameId !== null) {
            window.cancelAnimationFrame(frameId);
            frameId = null;
        } else if (!document.hidden && frameId === null) {
            lastTime = 0;
            frameId = window.requestAnimationFrame(animate);
        }
    });

    resize();
    frameId = window.requestAnimationFrame(animate);
});