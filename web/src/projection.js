/** Project world coordinates with y up and positive depth toward the viewer. */
export function projection(width, height, { yaw, pitch }, scale, perspective = true, centerY = height / 2) {
  const cy = Math.cos(yaw);
  const sy = Math.sin(yaw);
  const cp = Math.cos(pitch);
  const sp = Math.sin(pitch);

  return ([x, y, z]) => {
    const horizontal = cy * x - sy * z;
    const rotatedZ = sy * x + cy * z;
    const vertical = cp * y - sp * rotatedZ;
    const depth = sp * y + cp * rotatedZ;
    const zoom = perspective ? 7 / (7 - depth) : 1;
    return { x: width / 2 + scale * zoom * horizontal, y: centerY - scale * zoom * vertical, depth, zoom };
  };
}
