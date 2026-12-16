(() => {
  const ui = Object.fromEntries(['stage', 'audio', 'filename', 'play', 'export', 'time', 'progress', 'status', 'save', 'motions'].map(id => [id, document.getElementById(id)]));
  let context, analyser, destination, samples, example, audioBuffer, outputUrl;
  let imageReady = false, busy = false, sequence = 0, current = null, total = 5, mouth = 0, idleStart = performance.now();
  const motion = () => ui.motions.querySelector('input:checked')?.value || 'auto';
  const report = text => { ui.status.textContent = text; };
  const clock = seconds => `${String(Math.floor(seconds / 60)).padStart(2, '0')}:${String(Math.floor(seconds % 60)).padStart(2, '0')}`;
  function controls() {
    ui.play.disabled = !imageReady || busy || Boolean(current?.recording || current?.ending);
    ui.export.disabled = !imageReady || busy || Boolean(current && (!current.recording || current.ending));
    ui.play.textContent = current && !current.recording ? '停止播放' : '播放预览';
    ui.export.textContent = current?.recording ? '取消导出' : '导出视频';
  }
  function engine() {
    if (context) return;
    const AudioEngine = window.AudioContext || window.webkitAudioContext;
    if (!AudioEngine) throw new Error('此浏览器不支持 WebAudio，请使用新版 Chrome、Edge 或 Firefox。');
    context = new AudioEngine();
    analyser = context.createAnalyser();
    analyser.fftSize = 1024;
    samples = new Float32Array(analyser.fftSize);
    destination = context.createMediaStreamDestination();
    analyser.connect(context.destination);
    analyser.connect(destination);
  }
  function testAudio() {
    if (example) return example;
    example = context.createBuffer(1, context.sampleRate * 5, context.sampleRate);
    const channel = example.getChannelData(0);
    for (let index = 0; index < channel.length; index++) {
      const seconds = index / context.sampleRate, phase = seconds % 0.52;
      const envelope = phase < 0.37 ? Math.sin(Math.PI * phase / 0.37) ** 1.4 : 0;
      channel[index] = 0.24 * envelope * (0.75 * Math.sin(2 * Math.PI * 180 * seconds) + 0.25 * Math.sin(2 * Math.PI * 360 * seconds));
    }
    return example;
  }
  function complete(job) {
    if (job.completed) return;
    job.completed = true;
    job.source.onended = null;
    try { job.source.stop(); } catch {}
    job.source.disconnect();
    job.stream?.getTracks().forEach(track => track.stop());
    if (current === job) {
      current = null;
      mouth = 0;
      idleStart = performance.now();
      if (!job.cancelled && job.recording && job.chunks.length) {
        try {
          const mime = job.recorder.mimeType || job.chunks[0].type || 'video/webm';
          const url = URL.createObjectURL(new Blob(job.chunks, { type: mime }));
          if (outputUrl) URL.revokeObjectURL(outputUrl);
          outputUrl = url;
          ui.save.href = outputUrl;
          ui.save.download = `大肥鱼讲解.${mime.includes('mp4') ? 'mp4' : 'webm'}`;
          ui.save.hidden = false;
          ui.save.textContent = `备用下载：${ui.save.download}`;
          ui.save.click();
          report('视频已生成并开始下载；若未自动保存，请点击备用下载链接。');
        } catch (error) { report(`视频保存失败：${error.message}`); }
      } else report(job.error || (job.cancelled ? '已取消，恢复无声动作预览。' : job.recording ? '未生成有效视频数据，请换用新版 Chrome 或 Edge 重试。' : '播放结束，恢复无声动作预览。'));
      controls();
    }
    job.resolve();
  }
  function finish(job = current, cancelled = true) {
    if (!job) return Promise.resolve();
    job.cancelled ||= cancelled;
    if (!job.ending) {
      job.ending = true;
      job.source.onended = null;
      try { job.source.stop(); } catch {}
      job.source.disconnect();
      try {
        if (job.recorder && job.recorder.state !== 'inactive') job.recorder.stop();
        else complete(job);
      } catch (error) { job.error = error.message; complete(job); }
      controls();
    }
    return job.done;
  }
  async function start(recording) {
    if (busy || current || !imageReady) return;
    const ticket = ++sequence;
    busy = true;
    controls();
    try {
      engine();
      await context.resume();
      if (ticket !== sequence) return;
      if (document.hidden) throw new Error('请保持本页可见后再播放或导出。');
      const buffer = audioBuffer || testAudio(), source = context.createBufferSource();
      source.buffer = buffer;
      source.connect(analyser);
      const job = { source, recording, chunks: [], cancelled: false, started: context.currentTime + 0.06 };
      job.done = new Promise(resolve => { job.resolve = resolve; });
      current = job;
      total = buffer.duration;
      drawFrame(0, 0, motion());
      if (recording) {
        if (!window.MediaRecorder || !ui.stage.captureStream) throw new Error('此浏览器不支持视频导出，请使用新版 Chrome 或 Edge。');
        const types = ['video/webm;codecs=vp9,opus', 'video/webm;codecs=vp8,opus', 'video/webm', 'video/mp4;codecs=avc1.42E01E,mp4a.40.2', 'video/mp4'];
        const mimeType = types.find(type => MediaRecorder.isTypeSupported(type));
        job.stream = ui.stage.captureStream(24);
        destination.stream.getAudioTracks().forEach(track => job.stream.addTrack(track.clone()));
        job.recorder = new MediaRecorder(job.stream, { ...(mimeType ? { mimeType } : {}), videoBitsPerSecond: 5000000 });
        job.recorder.ondataavailable = event => { if (event.data.size) job.chunks.push(event.data); };
        job.recorder.onstop = () => complete(job);
        job.recorder.onerror = event => { job.error = event.error?.message || '录制失败，请更换浏览器后重试。'; finish(job); };
        job.recorder.start(250);
      }
      source.onended = () => { finish(job, false); };
      job.started = context.currentTime + 0.06;
      source.start(job.started);
      report(recording ? '正在实时导出，请保持本页可见；再次点击可取消。' : audioBuffer ? '正在播放本地音频，口型按音量变化；文件不会上传。' : '正在播放 5 秒合成测试音（非人声），口型按音量变化。');
    } catch (error) {
      if (ticket === sequence) {
        if (current) { current.error = error.message; await finish(); }
        else report(error.message);
      }
    } finally { if (ticket === sequence) { busy = false; controls(); } }
  }
  ui.play.addEventListener('click', () => current ? finish() : start(false));
  ui.export.addEventListener('click', () => current ? finish() : start(true));
  ui.audio.addEventListener('change', async () => {
    const ticket = ++sequence, file = ui.audio.files[0];
    busy = true;
    controls();
    await finish();
    if (ticket !== sequence) return;
    audioBuffer = null;
    total = 5;
    ui.filename.textContent = '内置示例音';
    try {
      if (file) {
        report('正在本机读取音频…');
        engine();
        const decoded = await context.decodeAudioData(await file.arrayBuffer());
        if (ticket !== sequence) return;
        if (!Number.isFinite(decoded.duration) || decoded.duration <= 0) throw new Error('音频没有有效时长。');
        audioBuffer = decoded;
        total = decoded.duration;
        ui.filename.textContent = file.name;
      }
      report('音频已就绪，可播放预览或导出视频；所有处理均在本机完成。');
    } catch (error) { if (ticket === sequence) { ui.audio.value = ''; report(`读取失败，已恢复内置示例音：${error.message}`); } }
    finally { if (ticket === sequence) { busy = false; idleStart = performance.now(); controls(); } }
  });
  function reset() { if (busy && !current) return; ++sequence; busy = false; finish(); mouth = 0; idleStart = performance.now(); controls(); }
  ui.motions.addEventListener('change', reset);
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) { reset(); context?.suspend().catch(error => report(error.message)); }
    else idleStart = performance.now();
  });
  let previousPaint = -Infinity;
  const preferStill = matchMedia('(prefers-reduced-motion: reduce)');
  function frame(now) {
    if (imageReady && !document.hidden && now - previousPaint >= 1000 / 30 - 1) {
      previousPaint = now;
      const seconds = current ? Math.max(0, Math.min(total, context.currentTime - current.started)) : 0;
      let power = 0;
      if (current) { analyser.getFloatTimeDomainData(samples); for (const sample of samples) power += sample * sample; }
      mouth = current ? mouth * 0.4 + Math.min(1, Math.max(0, (Math.sqrt(power / samples.length) - 0.008) * 7)) * 0.6 : 0;
      const elapsed = Math.max(0, (now - idleStart) / 1000);
      drawFrame(current ? seconds : preferStill.matches ? 1 : elapsed, mouth, motion());
      ui.time.textContent = `${clock(seconds)} / ${clock(total)}`;
      ui.progress.value = seconds / total;
    }
    requestAnimationFrame(frame);
  }
  controls();
  costumesReady.then(() => { imageReady = true; idleStart = performance.now(); controls(); report('选择动作即可预览。导入旁白后，口型会跟随音量变化。'); requestAnimationFrame(frame); }).catch(error => report(`角色图片加载失败：${error.message}`));
  window.addEventListener('pagehide', () => { reset(); if (outputUrl) { URL.revokeObjectURL(outputUrl); outputUrl = null; ui.save.hidden = true; } });
})();
