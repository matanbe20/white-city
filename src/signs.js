// Shop signs with invented names (no real brands): 64 boards in one picture, Hebrew first as in the city, some in English, some in Arabic.
import * as THREE from 'three/webgpu';
const TRADE = [['קפה', 'שקמה', 'חוף', 'רימון', 'נענע', 'לילך'], ['מאפיית', 'שחר', 'השדרה', 'זרעים', 'חיטה', 'בוקר'], ['פרחי', 'נווה', 'כרמית', 'הגן', 'ורד', 'אביב'], ['אופטיקה', 'מבט', 'עדשה', 'בהיר'], ['ספרי', 'פינה', 'עלים', 'דפדף'], ['מכולת', 'השכונה', 'גבי', 'הפינה', 'ציון'], ['פיצוחי', 'הדרום', 'שקד', 'מלכה'], ['מספרת', 'גלים', 'רונית', 'תלתל'], ['פלאפל', 'הנשיא', 'זהב', 'ברכה'], ['חומוס', 'אבו נור', 'הצריף', 'סבא'], ['גלידת', 'שלג', 'תות', 'קיץ'], ['אופני', 'רוח', 'גלגל', 'שביל'], ['בגדי', 'תכלת', 'ים', 'חוט'], ['מיצי', 'הדר', 'פרי', 'שמש']];
const EN = ['NIMBO', 'Salt & Sun', 'Kav 5', 'ORLO', 'Little Fig', 'Mint Room', 'VELA', 'Tide Bar', 'Olive & Co', 'Pashut', 'LUMA', 'Dune', 'Corner 32', 'Sabra Lab'], AR = ['مخبز الزيتون', 'قهوة البحر', 'حلويات الياسمين', 'عصير الليمون'];
const INK = [['#f4f1e8', '#1d2b3a'], ['#1c1c1c', '#f2ead6'], ['#b3261e', '#fff6e6'], ['#0f5b4a', '#f6efda'], ['#1f4f9e', '#ffffff'], ['#f0b429', '#2a1c08'], ['#e9e4d6', '#8a2f22'], ['#234033', '#e8c66a'], ['#d9562b', '#fff7ea'], ['#ffffff', '#c0392b'], ['#2f2a45', '#f3c9d4'], ['#dfe8ea', '#17586b']];
export function signTexture() {
  const c = document.createElement('canvas'); c.width = c.height = 2048; const x = c.getContext('2d'); let s = 77; const R = () => (s = s * 16807 % 2147483647) / 2147483647; x.textAlign = 'center'; x.textBaseline = 'middle';
  for (let i = 0; i < 64; i++) {
    const px = i % 4 * 512, py = (i >> 2) * 128, [bg, fg] = INK[Math.floor(R() * INK.length)], k = R(), t = TRADE[i % TRADE.length], he = k < .68, text = he ? t[0] + ' ' + t[1 + Math.floor(R() * (t.length - 1))] : k < .92 ? EN[i % EN.length] : AR[i % AR.length];
    x.fillStyle = bg; x.fillRect(px, py, 512, 128); x.save(); x.beginPath(); x.rect(px, py, 512, 128); x.clip(); x.fillStyle = fg; x.direction = he || k >= .92 ? 'rtl' : 'ltr'; const f = R(); let z = 76; const font = () => `${f < .5 ? 800 : 500} ${z}px ${f < .7 ? 'Arial, "Noto Sans Hebrew", sans-serif' : '"David", "Times New Roman", serif'}`; x.font = font(); while (x.measureText(text).width > 440 && z > 30) { z -= 4; x.font = font(); }
    x.fillText(text, px + 256, py + 68); if (R() < .35) { x.fillRect(px + 30, py + 112, 452, 4); } x.restore();
  }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = 8; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; return t;
}
