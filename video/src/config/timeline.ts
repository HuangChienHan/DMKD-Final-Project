import rows from "./timeline.json";
import files from "./media.json";
export const media: Record<string, number> = files;
export type Key = {
  frame: number;
  label: string;
  region: number[] | null;
  camera: number[];
  zoom: number;
  asset: string;
  trace?: string[];
  outline?: string[];
  members?: { name: string; studentId: string }[];
};
export type Scene = Omit<(typeof rows)[number], "keys" | "subtitles"> & {
  keys: Key[];
  subtitles: { from: number; to: number; text: string; zh?: string }[];
};
export const timeline: Scene[] = rows;
export function captions(s: Scene): Scene["subtitles"] {
  return s.subtitles;
}
