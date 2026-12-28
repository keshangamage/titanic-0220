/** The words in the corner of a picture. */
export interface CaptionInfo {
  time: string;
  half: string;
  /** Date, and the place where it is not simply the ship from outside. */
  where: string;
  title: string;
  /** What kind of picture this is, so that it is never taken for a photograph. */
  kind: string;
}

const DISPLAY = "'Libre Caslon Display', 'Times New Roman', serif";
const SERIF = "'Libre Caslon Text', Georgia, serif";
const SANS = "'Libre Franklin Variable', system-ui, sans-serif";

/**
 * Draws the caption over a picture of any size. The screen and the saved file
 * both come from here, so what is framed is what is saved. `unit` is the number
 * of drawn pixels to one pixel on the screen.
 */
export function drawCaption(ctx: CanvasRenderingContext2D, w: number, h: number, unit: number, info: CaptionInfo): void {
  const cssW = w / unit;
  const cssH = h / unit;
  // Large enough to read once the picture has shrunk to the width of a phone.
  const k = unit * Math.max(0.7, Math.min(1.7, Math.min(cssW / 760, cssH / 560)));
  const pad = 26 * k;

  const shade = ctx.createLinearGradient(0, h - 150 * k, 0, h);
  shade.addColorStop(0, 'rgb(7 17 28 / 0)');
  shade.addColorStop(0.55, 'rgb(7 17 28 / 0.34)');
  shade.addColorStop(1, 'rgb(7 17 28 / 0.72)');
  ctx.fillStyle = shade;
  ctx.fillRect(0, h - 150 * k, w, 150 * k);

  ctx.textBaseline = 'alphabetic';
  const set = (font: string, colour: string, align: CanvasTextAlign = 'left') => {
    ctx.font = font;
    ctx.fillStyle = colour;
    ctx.textAlign = align;
  };
  const IVORY = '#f1eadb';
  const MUTE = 'rgb(241 234 219 / 0.74)';

  set(`400 ${15 * k}px ${SERIF}`, IVORY);
  const titleWide = ctx.measureText(info.title).width;
  set(`500 ${13 * k}px ${SANS}`, MUTE);
  const whereWide = ctx.measureText(info.where).width;
  // Side by side where there is room for both, one above the other where there is not.
  const stacked = whereWide + titleWide + 2 * pad + 30 * k > w;
  const base = h - pad;

  let foot = base;
  if (stacked) {
    set(`500 ${12.5 * k}px ${SANS}`, MUTE);
    ctx.fillText(`${info.title}. ${info.kind}`, pad, base);
    foot = base - 21 * k;
  } else {
    set(`400 ${15 * k}px ${SERIF}`, IVORY, 'right');
    ctx.fillText(info.title, w - pad, base - 20 * k);
    set(`500 ${12.5 * k}px ${SANS}`, MUTE, 'right');
    ctx.fillText(info.kind, w - pad, base);
  }
  set(`500 ${13 * k}px ${SANS}`, MUTE);
  ctx.fillText(info.where, pad, foot);
  set(`400 ${50 * k}px ${DISPLAY}`, IVORY);
  const top = foot - 22 * k;
  ctx.fillText(info.time, pad - 1.5 * k, top);
  const wide = ctx.measureText(info.time).width;
  set(`500 ${14 * k}px ${SANS}`, IVORY);
  ctx.fillText(info.half, pad + wide + 6 * k, top);
}

/** Canvas text falls back without a word if a face has not been used on the page yet. */
export const loadFaces = (): Promise<unknown> =>
  Promise.all([document.fonts.load(`40px ${DISPLAY}`), document.fonts.load(`16px ${SERIF}`), document.fonts.load(`500 14px ${SANS}`)]).catch(() => null);
