// The LHCb detector on the home page: a small WebGL2 renderer, no libraries.
// Scrolling turns the view and takes the first particles from the collision point to the far end; the visitor can also drag to turn it.
// The button runs the next simulated collision. Pressed quickly, several are in flight together.
{
  const canvas = document.querySelector('canvas.lhcb'), button = document.querySelector('.collide');
  const fail = () => { button?.remove(); for (const e of canvas.closest('.stage').querySelectorAll('source, img')) for (const k of ['src', 'srcset'])      // no 3D: a still picture with all the tracks
    if (e.hasAttribute(k)) e.setAttribute(k, e.getAttribute(k).replace(/(-tracks)?\.webp/, '-tracks.webp')); };
  const gl = canvas.getContext('webgl2', {antialias: true, alpha: true, premultipliedAlpha: true, powerPreference: 'low-power'});
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), mix = (a, b, t) => a + (b - a) * t;

  const program = (vs, fs) => {
    const p = gl.createProgram();
    for (const [type, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
      const s = gl.createShader(type); gl.shaderSource(s, '#version 300 es\nprecision highp float;\n' + src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s));
      gl.attachShader(p, s);
    }
    gl.linkProgram(p); return p;
  };
  const vao = (arrays, index) => {
    const v = gl.createVertexArray(); gl.bindVertexArray(v);
    arrays.forEach(([data, size, type, norm], i) => { gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
      gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, size, type, norm, 0, 0); });
    if (index) { gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, index, gl.STATIC_DRAW); }
    gl.bindVertexArray(null); return v;
  };

  // unpack the model: positions, colours and triangles are stored as differences, see tools/detector
  const unpack = buf => {
    const n = new DataView(buf).getUint32(0, true), head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n))), {v, t} = head;
    let o = 4 + n; const b = new Uint8Array(buf);
    const pos = new Int16Array(v * 3), col = new Uint8Array(v * 3), tri = new Uint32Array(t * 3);
    for (let k = 0; k < 3; k++) { let s = 0; const q = o + k * v * 2; for (let i = 0; i < v; i++) { s = (s + (b[q + i] | b[q + v + i] << 8)) << 16 >> 16; pos[i * 3 + k] = s; } }
    o += v * 6;
    for (let k = 0; k < 3; k++) { let s = 0; for (let i = 0; i < v; i++) { s = s + b[o + k * v + i] & 255; col[i * 3 + k] = s; } }
    o += v * 3; const m = t * 3;
    for (let i = 0, s = 0; i < m; i++) { const z = b[o + i] | b[o + m + i] << 8 | b[o + 2 * m + i] << 16; s += z >>> 1 ^ -(z & 1); tri[i] = s; }
    o += m * 3;
    return {head, pos, col, tri, floor: b.slice(o)};
  };

  // tracks as thin tubes: every point knows how far along the beam it is, so the front can cut them
  const tubes = (tracks, scale) => {
    const P = [], N = [], K = [], I = [], S = 6;
    for (const {m, p} of tracks) {
      const base = P.length / 3;
      p.forEach((q, i) => {
        const a = p[Math.max(0, i - 1)], b = p[Math.min(p.length - 1, i + 1)], d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], l = Math.hypot(...d) || 1;
        const u = [-d[2] / l, 0, d[0] / l], ul = Math.hypot(...u), e = u.map(x => x / ul), f = [(d[1] * e[2] - d[2] * e[1]) / l, (d[2] * e[0] - d[0] * e[2]) / l, (d[0] * e[1] - d[1] * e[0]) / l];
        for (let k = 0; k < S; k++) { const c = Math.cos(k / S * 2 * Math.PI), s = Math.sin(k / S * 2 * Math.PI); P.push(...q); N.push(c * e[0] + s * f[0], c * e[1] + s * f[1], c * e[2] + s * f[2]); K.push(m); }
        if (i) for (let k = 0; k < S; k++) { const x = base + (i - 1) * S, k2 = (k + 1) % S; I.push(x + k, x + k2, x + S + k, x + k2, x + S + k2, x + S + k); }
      });
    }
    return {v: vao([[new Float32Array(P), 3, gl.FLOAT, false], [new Float32Array(N), 3, gl.FLOAT, false], [new Float32Array(K), 1, gl.FLOAT, false]], new Uint32Array(I)), n: I.length};
  };

  const start = buf => {
    const {head, pos, col, tri, floor} = unpack(buf);
    const solid = program(`layout(location=0) in vec3 p; layout(location=1) in vec3 c; uniform mat4 M; uniform float s; out vec3 C; void main(){ C=c; gl_Position=M*vec4(p*s,1.); }`,
      `in vec3 C; uniform float dim; out vec4 o; void main(){ o=vec4(C*dim,1.); }`);
    const shade = program(`uniform mat4 M; uniform vec4 r; uniform float z; out vec2 u; void main(){ u=vec2(gl_VertexID&1,gl_VertexID>>1); gl_Position=M*vec4(mix(r.xz,r.yw,u),z,1.); }`,
      `in vec2 u; uniform sampler2D t; uniform float k; out vec4 o; void main(){ o=vec4(.10,.12,.22,1.)*texture(t,u).r*k; }`);
    const line = program(`layout(location=0) in vec3 p; layout(location=1) in vec3 n; layout(location=2) in float m; uniform mat4 M; uniform float w; out float x; out float L; flat out float Q; void main(){ x=p.x; Q=m; L=.72+.38*dot(n,normalize(vec3(-.5,-.6,.8))); gl_Position=M*vec4(p+n*w*(1.+m*.9),1.); }`,
      `in float x; in float L; flat in float Q; uniform float front,tail; uniform vec3 a,b; out vec4 o; void main(){ if(x>front||x<tail) discard; o=vec4(mix(a,b,Q)*L,1.)*clamp((x-tail)/1.5,0.,1.); }`);
    const dot = program(`layout(location=0) in vec4 p; uniform mat4 M; uniform float px; flat out float Q; void main(){ Q=p.w; gl_Position=M*vec4(p.xyz,1.); gl_PointSize=px*(1.+p.w*.5)/gl_Position.w; }`,
      `flat in float Q; uniform float fade; uniform vec3 a,b; out vec4 o; void main(){ float d=length(gl_PointCoord-.5)*2.; float k=1.-smoothstep(.8,1.,d); if(k<=0.) discard; o=vec4(mix(a,b,Q),1.)*k*fade; }`);
    const U = (p, n) => gl.getUniformLocation(p, n);
    const model = vao([[pos, 3, gl.SHORT, false], [col, 3, gl.UNSIGNED_BYTE, true]], tri), none = gl.createVertexArray();
    const events = [head.tracks, ...(head.more || [])], drawn = [], shape = e => drawn[e] ||= tubes(events[e]), END = Math.max(...events.flat().map(t => t.p.at(-1)[0]));
    const heads = new Float32Array(Math.max(...events.map(e => e.length)) * 4), hb = gl.createBuffer(), hv = gl.createVertexArray();
    gl.bindVertexArray(hv); gl.bindBuffer(gl.ARRAY_BUFFER, hb); gl.bufferData(gl.ARRAY_BUFFER, heads.byteLength, gl.DYNAMIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 0, 0);
    const [fw, fh, x0, x1, y0, y1, fz] = head.floor;
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture()); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, fw, fh, 0, gl.RED, gl.UNSIGNED_BYTE, floor);
    for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);

    // camera: look at a point on the beam from an angle; "place" says where that point lands on the canvas and how large 1 m is
    const camera = (az, el, W, H, place) => {
      const D = 46, a = az * Math.PI / 180, e = el * Math.PI / 180, T = [9.7, 0, 0];
      const f = [Math.sin(a) * Math.cos(e), Math.cos(a) * Math.cos(e), -Math.sin(e)], r = [Math.cos(a), -Math.sin(a), 0], u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]];
      const E = T.map((t, i) => t - f[i] * D), dt = v => v[0] * E[0] + v[1] * E[1] + v[2] * E[2], n = 10, F = 110;
      const sx = 2 * place.m * D / W, sy = 2 * place.m * D / H, ox = 2 * place.x / W - 1, oy = 1 - 2 * place.y / H, A = (F + n) / (F - n), B = -2 * F * n / (F - n);
      const row = (s, v, o) => [s * v[0] + o * f[0], s * v[1] + o * f[1], s * v[2] + o * f[2], -(s * dt(v) + o * dt(f))];
      const X = row(sx, r, ox), Y = row(sy, u, oy), Z = [A * f[0], A * f[1], A * f[2], -A * dt(f) + B], O = [f[0], f[1], f[2], -dt(f)];
      return new Float32Array([0, 1, 2, 3].flatMap(i => [X[i], Y[i], Z[i], O[i]]));
    };

    const dark = () => (document.documentElement.dataset.theme || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light')) === 'dark';
    const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let p = still ? .45 : 0, reach = .5, turn = 0, wantTurn = 0, frame = 0;
    // collisions on screen, newest last. e: which event; x: how far the particles are (null: follow the scroll)
    let shots = [{e: 0, x: null}];
    const front = s => s.x ?? (still ? END : mix(.4, END, clamp(p / reach)));        // with the scroll, they arrive while the detector is still in view
    const draw = () => {
      const box = canvas.getBoundingClientRect(), dpr = Math.min(2, devicePixelRatio || 1), W = Math.round(box.width * dpr), H = Math.round(box.height * dpr);
      if (!W || !H) return;
      if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; }
      const css = getComputedStyle(canvas), num = n => parseFloat(css.getPropertyValue(n));
      const M = camera(mix(27, 4, p) + turn, mix(17, 12, p), W, H, {x: num('--x') * W, y: num('--y') * H, m: num('--size') * W});
      const night = dark();
      const a = night ? [.62, .72, 1] : [.11, .27, .80], b = night ? [1, .50, .58] : [.80, .10, .28];
      gl.viewport(0, 0, W, H); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      gl.enable(gl.DEPTH_TEST); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      gl.depthMask(false); gl.useProgram(shade); gl.bindVertexArray(none); gl.uniformMatrix4fv(U(shade, 'M'), false, M); gl.uniform4f(U(shade, 'r'), x0, x1, y0, y1); gl.uniform1f(U(shade, 'z'), fz); gl.uniform1f(U(shade, 'k'), night ? .9 : .62); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      gl.depthMask(true); gl.useProgram(solid); gl.bindVertexArray(model); gl.uniformMatrix4fv(U(solid, 'M'), false, M); gl.uniform1f(U(solid, 's'), 1 / head.scale); gl.uniform1f(U(solid, 'dim'), night ? .86 : 1); gl.drawElements(gl.TRIANGLES, tri.length, gl.UNSIGNED_INT, 0);
      for (let i = shots.length; i--;) {        // each collision clears the tracks of the one before it as it goes through
        const s = shots[i], x = front(s), tail = shots[i + 1] ? front(shots[i + 1]) : -99, trk = shape(s.e);
        gl.useProgram(line); gl.bindVertexArray(trk.v); gl.uniformMatrix4fv(U(line, 'M'), false, M); gl.uniform1f(U(line, 'front'), x); gl.uniform1f(U(line, 'tail'), tail); gl.uniform1f(U(line, 'w'), .027); gl.uniform3f(U(line, 'a'), ...a); gl.uniform3f(U(line, 'b'), ...b); gl.drawElements(gl.TRIANGLES, trk.n, gl.UNSIGNED_INT, 0);
        let n = 0;
        for (const {m, p: q} of events[s.e]) { const i = q.findIndex(z => z[0] >= x); if (i > 0) { const [c, d] = [q[i - 1], q[i]], t = (x - c[0]) / (d[0] - c[0]); heads.set([x, mix(c[1], d[1], t), mix(c[2], d[2], t), m], 4 * n++); } }
        gl.useProgram(dot); gl.bindVertexArray(hv); gl.bindBuffer(gl.ARRAY_BUFFER, hb); gl.bufferSubData(gl.ARRAY_BUFFER, 0, heads); gl.uniformMatrix4fv(U(dot, 'M'), false, M); gl.uniform1f(U(dot, 'fade'), clamp((END - tail) / 1.5)); gl.uniform1f(U(dot, 'px'), .23 * num('--size') * W * 46); gl.uniform3f(U(dot, 'a'), ...a); gl.uniform3f(U(dot, 'b'), ...b); gl.drawArrays(gl.POINTS, 0, n);
      }
      gl.bindVertexArray(null);
    };

    const goal = () => {
      if (still) return .45;
      const r = canvas.getBoundingClientRect(), all = Math.max(160, r.bottom + scrollY - 60), beam = r.top + scrollY + r.height * parseFloat(getComputedStyle(canvas).getPropertyValue('--y'));
      reach = clamp((beam - 130) / all, .25, .7);        // the last particle arrives when the beam line is 130 px from the top of the window
      return clamp(scrollY / all);
    };
    // the particles cross the detector in 2.2 s; a collision leaves the screen when the next one has reached the far end
    const fly = dt => { for (const s of shots) if (s.x !== null) s.x = Math.min(END, s.x + END * dt / 2200);
      while (shots.length > 1 && shots[1].x >= END) shots.shift();
      return shots.some(s => s.x !== null && s.x < END); };
    let pressed = -1e3;
    const collide = () => { const now = performance.now(), e = (shots.at(-1).e + 1) % events.length; if (now - pressed < 90) return;        // a key held down repeats very fast
      pressed = now; for (const s of shots) s.x ??= front(s);
      shots = still ? [{e, x: END}] : [...shots.filter(s => s.x > 1), {e, x: .4}]; wake(); };
    let last = 0;
    const tick = now => { const to = goal(), dt = Math.min(100, last ? now - last : 16), busy = fly(dt); last = now;       // ease by time, not by frame, so slow devices keep up
      p += (to - p) * (1 - Math.exp(-dt / 170)); turn += (wantTurn - turn) * (1 - Math.exp(-dt / 75));
      if (!busy && Math.abs(to - p) < .001 && Math.abs(wantTurn - turn) < .05) { p = to; turn = wantTurn; frame = 0; last = 0; } else frame = requestAnimationFrame(tick);
      draw(); };
    const wake = () => { frame ||= requestAnimationFrame(tick); };
    p = goal(); draw(); canvas.classList.add('on');
    if (!still) addEventListener('scroll', wake, {passive: true});
    new ResizeObserver(wake).observe(canvas); matchMedia('(prefers-color-scheme: dark)').addEventListener('change', wake);
    new MutationObserver(wake).observe(document.documentElement, {attributes: true, attributeFilter: ['data-theme']});
    button?.addEventListener('click', collide);
    let grab = null;
    canvas.addEventListener('pointerdown', e => { grab = [e.clientX, wantTurn]; canvas.setPointerCapture(e.pointerId); });
    canvas.addEventListener('pointermove', e => { if (grab) { wantTurn = clamp(grab[1] - (e.clientX - grab[0]) * .16, -38, 42); wake(); } });
    for (const n of ['pointerup', 'pointercancel']) canvas.addEventListener(n, () => { grab = null; });
    canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); canvas.classList.remove('on'); fail(); });
    globalThis.lhcbView = {set: (q, t = 0) => { p = q; turn = wantTurn = t; draw(); }, shots: () => shots.map(s => ({...s}))};
  };

  if (!gl || !globalThis.DecompressionStream) fail();
  else fetch(canvas.dataset.src).then(r => { if (!r.ok) throw Error(r.status); return new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(); })
    .then(start).catch(e => { console.warn('LHCb view:', e); fail(); });
}
