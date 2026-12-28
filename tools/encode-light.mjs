// Packs a room's baked light for the browser: node tools/encode-light.mjs <in> <out.webp> <out-half.webp>
// Near-lossless: no value moves by more than 2 steps in 255 in the light, or 4 in the mask. Ordinary lossy
// colour is no use here, because it turns the soft falloff on a wall into visible squares.
// The half-size copy is for phones and low quality.
import sharp from 'sharp';

const [, , from, full, half] = process.argv;
const mask = /-mask\.webp$/.test(full);
const source = await sharp(from).removeAlpha().png().toBuffer();
const { width } = await sharp(source).metadata();
// Green in the mask is the second set of lamps, with edges to keep. Without any, only soft shading is left,
// and that needs half the size.
const { channels } = await sharp(source).stats();
const soft = mask && channels[1].mean < 0.5;
const packed = (size) => {
  const img = sharp(source);
  if (size !== width) img.resize(size, size, { kernel: 'cubic' });
  return img.webp({ nearLossless: true, quality: mask ? 40 : 60, effort: 5 });
};
const size = soft ? width / 2 : width;
await Promise.all([packed(size).toFile(full), packed(size / 2).toFile(half)]);
