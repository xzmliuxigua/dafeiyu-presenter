const stage = document.getElementById('stage');
const brush = stage.getContext('2d', { alpha: false });
const loadImage = url => {
  const image = new Image();
  image.src = url;
  return image;
};
const portrait = loadImage(assets.portrait);
const relaxed = loadImage(assets.relaxed);
const sprites = Object.fromEntries(Object.entries(assets.hands).map(([key, url]) => [key, loadImage(url)]));
const costumesReady = Promise.all([portrait, relaxed, ...Object.values(sprites)].map(image => image.decode()));

function strokePath(points, color, weight) {
  brush.strokeStyle = color;
  brush.lineWidth = weight;
  brush.beginPath();
  brush.moveTo(...points[0]);
  for (const point of points.slice(1)) brush.lineTo(...point);
  brush.stroke();
}

function drawHand([side, style, wristX, wristY, degrees]) {
  const [baseX, baseY] = assets.shoulders[side];
  const angle = degrees * Math.PI / 180;
  const elbow = [baseX + (side ? 24 : -24), baseY + 21.5];
  const cuff = [wristX + Math.sin(angle) * 29, wristY + Math.cos(angle) * 29];
  const arm = [[baseX, baseY], elbow, cuff];
  brush.save();
  brush.scale(2, 2);
  brush.lineCap = 'round';
  brush.lineJoin = 'round';
  strokePath(arm, '#291e2a', 98);
  strokePath(arm, '#303956', 92);
  strokePath([[elbow[0] - 5, elbow[1] + 22], [cuff[0] - 5, cuff[1] + 19]], '#22273f', 19);
  strokePath([[elbow[0] - 9, elbow[1] - 14], [cuff[0] - 9, cuff[1] - 16]], '#414f71', 13.5);
  brush.translate(wristX, wristY);
  brush.rotate(-angle);
  if (side) brush.scale(-1, 1);
  const sprite = sprites[style];
  brush.drawImage(sprite, -assets.anchor[0], -assets.anchor[1], sprite.width / 2, sprite.height / 2);
  brush.restore();
}

function oval(centerX, centerY, width, height, color) {
  brush.beginPath();
  brush.ellipse(centerX, centerY, width, height, -0.1, 0, 2 * Math.PI);
  brush.fillStyle = color;
  brush.fill();
}

function drawFrame(seconds, openness, selected) {
  const name = selected === 'auto' ? assets.sequence[Math.floor(seconds / 3) % assets.sequence.length] : selected;
  const pose = assets.poses[name];
  const [matrix, smile, hands] = pose.frames[Math.floor(seconds * 24) % pose.frames.length];
  brush.fillStyle = '#0a303e';
  brush.fillRect(0, 0, stage.width, stage.height);
  brush.save();
  brush.scale(stage.width / 1920, stage.height / 1080);
  brush.transform(...matrix);
  brush.drawImage(pose.relaxed || selected === 'auto' ? relaxed : portrait, 0, 0, 1920, 1080);
  for (const arm of hands) drawHand(arm);
  if (openness > .09 || smile > .5) oval(944, 704, 30, 12, '#f8eade');
  if (openness > .09) {
    const radius = 4 + 16 * openness;
    oval(944, 708, 19 + 8 * openness, radius + 2.5, '#422c23');
    oval(944, 708, 15 + 8 * openness, radius - 1, '#ac484b');
    oval(946, 708 + .42 * radius, 11 + 5 * openness, radius * .42, '#f39982');
  } else if (smile > .5) {
    brush.beginPath();
    brush.ellipse(944, 698, 21, 15, -.12, .3, Math.PI - .3);
    brush.lineWidth = 5;
    brush.strokeStyle = '#47241d';
    brush.stroke();
  }
  brush.restore();
}
