// Twelve goods, drawn to differ in outline as well as colour. 40 x 48 each, standing on the shelf.
const I = '#2a1a4a', s = `stroke="${I}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"`;
const p = (d, f, x = '') => `<path d="${d}" fill="${f}" ${s} ${x}/>`, c = (x, y, r, f) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${f}" ${s}/>`, l = d => `<path d="${d}" fill="none" ${s}/>`;
export const ART = {
  lemon: p('M20 14C31 14 36 24 34 33C32 42 26 46 20 46C14 46 8 42 6 33C4 24 9 14 20 14Z', '#ffd82e') + p('M20 14C20 8 26 4 33 6C32 12 27 15 20 14Z', '#3fae5a') + l('M12 28C12 24 14 21 17 20'),
  teapot: p('M31 24C39 20 39 14 36 12', 'none') + p('M8 26C2 26 2 38 10 38', 'none') + p('M8 22H32C35 36 31 46 20 46C9 46 5 36 8 22Z', '#38b6ff') + p('M11 22C11 14 29 14 29 22Z', '#e8f7ff') + c(20, 13, 3, '#ff4a32'),
  boot: p('M10 8H25V28C33 29 37 33 37 41H10Z', '#a3582b') + p('M8 41H38V46H8Z', '#5e2f16') + p('M9 5H26V12H9Z', '#ffcf9e') + l('M19 18H25M19 24H25'),
  umbrella: l('M20 10V40C20 47 29 47 29 40') + p('M3 27C3 12 13 6 20 6C27 6 37 12 37 27C33 22 29 22 26 27C23 22 17 22 14 27C11 22 7 22 3 27Z', '#8f4bff') + l('M20 6V3'),
  cactus: p('M15 40V16C15 8 25 8 25 16V40Z', '#27a35a') + p('M15 32H10C5 32 5 28 5 21C5 17 10 17 10 21V26H15Z', '#27a35a') + p('M25 28H30V17C30 13 35 13 35 17V25C35 31 33 33 25 33Z', '#27a35a') + p('M9 37H31L28 46H12Z', '#ff7a3c') + c(20, 9, 3, '#ff7fb5'),
  guitar: p('M18 4H22V26H18Z', '#6b3a1e') + p('M20 22C26 22 29 25 27 30C33 33 32 46 20 46C8 46 7 33 13 30C11 25 14 22 20 22Z', '#e23b4e') + c(20, 34, 4, '#2a1a4a') + l('M15 4H25'),
  radio: l('M28 18L35 5') + p('M3 18H37V46H3Z', '#1fb7a6') + c(13, 32, 7, '#f2fffd') + p('M24 24H33V30H24Z', '#ffe27a') + l('M24 36H33M24 41H33'),
  fish: p('M20 4L30 13C35 24 28 34 20 38C12 34 5 24 10 13Z', '#ff8b3d') + p('M20 36L31 46H9Z', '#ff8b3d') + c(16, 15, 2, '#2a1a4a') + l('M12 25C17 28 23 28 28 25'),
  mushroom: p('M14 26H26L28 46H12Z', '#fff1d9') + p('M3 27C3 6 37 6 37 27Z', '#f2352b') + c(13, 19, 3, '#fff') + c(26, 17, 3.6, '#fff'),
  balloon: l('M20 34C16 39 24 41 20 47') + p('M20 3C31 3 34 12 33 19C32 28 24 34 20 34C16 34 8 28 7 19C6 12 9 3 20 3Z', '#ff6fb0') + l('M14 12C14 10 16 8 18 8'),
  gift: p('M5 24H35V46H5Z', '#c9f25a') + p('M3 17H37V25H3Z', '#a6dc2f') + p('M17 17H23V46H17Z', '#2447d8') + p('M20 17C10 17 8 6 14 6C18 6 20 12 20 17C20 12 22 6 26 6C32 6 30 17 20 17Z', '#2447d8'),
  clock: l('M11 41L7 46M29 41L33 46') + c(9, 13, 5, '#fff') + c(31, 13, 5, '#fff') + c(20, 28, 15, '#2a4f7c') + c(20, 28, 10.5, '#fff') + l('M20 21V28H26'),
};
export const svg = (g, w = 40) => `<svg viewBox="0 0 40 48" width="${w}" aria-hidden="true">${ART[g]}</svg>`;
