/* eslint-disable @typescript-eslint/no-require-imports */
// End-to-end walkthrough of the demo (PLAN.md section 9), in a real browser.
// Needs fresh test data and a running app:
//   npm run db:reset && npm run build && npm start      (in one terminal)
//   npm run test:demo                                   (in another)
// Uses Playwright, which is not a project dependency: install it once with
//   npm install --no-save playwright && npx playwright install chromium
// Screenshots go to test-results/ (git-ignored).
const { chromium } = require('playwright');
const BASE = process.env.BASE_URL ?? 'http://localhost:3000';

const SHOTS = require('path').join(__dirname, '..', 'test-results') + '/';
require('fs').mkdirSync(SHOTS, { recursive: true });
const PW = 'Test1234!';
let failures = 0;
const seen = (page, sel) => page.waitForSelector(sel, { timeout: 8000 }).then(() => true, () => false);
const check = (cond, msg) => { console.log((cond ? 'PASS ' : 'FAIL ') + msg); if (!cond) failures++; };

async function as(browser, email) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const page = await ctx.newPage();
  const origGoto = page.goto.bind(page);
  page.goto = async (u, o) => { const r = await origGoto(u, o); await page.waitForLoadState('networkidle'); return r; };
  page.on('pageerror', (e) => { console.log('PAGE ERROR', e.message); failures++; });
  await page.goto(BASE + '/login');
  await page.fill('input[name=email]', email);
  await page.fill('input[name=password]', PW);
  await Promise.all([page.waitForURL((u) => !u.pathname.startsWith('/login')), page.click('button[type=submit]')]);
  return page;
}

(async () => {
  const browser = await chromium.launch();

  // 1. New coach completes profile, sets hours, starts trial.
  let coach = await as(browser, 'coach.nou@demo.test');
  check(coach.url().endsWith('/cont/profil'), 'coach lands on /cont/profil');
  await coach.check('input[name=sports][value=tenis]');
  await coach.selectOption('select[name=city]', 'București');
  await coach.fill('input[name=area]', 'Drumul Taberei');
  await coach.fill('input[name=venue]', 'Parcul Drumul Taberei');
  await coach.fill('input[name=price_eur]', '20');
  await coach.fill('textarea[name=bio]', 'Răbdare și program personalizat, în ritmul tău. Lucrez cu începători.');
  await coach.fill('textarea[name=cancellation_terms]', 'Anulare gratuită cu 12 ore înainte.\nSub 12 ore: ședința se plătește integral.');
  await coach.click('button:has-text("Salvează profilul")');
  await coach.waitForSelector('text=Profilul a fost salvat.');
  check(true, 'profile saved');
  await coach.goto(BASE + '/cont/calendar');
  for (let d = 1; d <= 7; d++) {
    await coach.selectOption('select[name=weekday]', String(d));
    await coach.fill('input[name=start_time]', '08:00');
    await coach.fill('input[name=end_time]', '21:00');
    await coach.click('button:has-text("Adaugă")');
    await coach.waitForFunction((n) => document.querySelectorAll('main li').length >= n, d);
  }
  // Overlap is refused.
  await coach.selectOption('select[name=weekday]', '1');
  await coach.fill('input[name=start_time]', '09:00');
  await coach.fill('input[name=end_time]', '10:00');
  await coach.click('button:has-text("Adaugă")');
  await coach.waitForSelector('text=se suprapune');
  check(true, 'overlapping hours refused');
  await coach.goto(BASE + '/cont/abonament');
  await coach.click('button:has-text("Începe proba gratuită")');
  await coach.waitForSelector('text=Probă activă');
  check(await coach.isVisible('text=Profilul tău nu apare încă în căutare.'), 'trial active but not visible before approval');
  await coach.screenshot({ path: SHOTS + 'subscription.png', fullPage: true });

  // Not in search yet.
  let anon = await (await browser.newContext()).newPage();
  await anon.goto(BASE + '/antrenori?sport=tenis');
  check(!(await anon.isVisible('text=Maria Georgescu')), 'unapproved coach hidden from search');
  check(!(await anon.isVisible('text=Paul Neagu')), 'expired coach hidden from search');
  check(!(await anon.isVisible('text=George Bucur')), 'pending coach hidden from search');

  // 2. Admin approves.
  const admin = await as(browser, 'admin@demo.test');
  check(admin.url().endsWith('/admin'), 'admin lands on /admin');
  await admin.goto(BASE + '/admin/antrenori?status=pending');
  const card = admin.locator('section', { has: admin.locator('h2', { hasText: 'Maria Georgescu' }) });
  await card.locator('button:has-text("Aprobă")').click();
  await admin.waitForSelector('h2:has-text("Maria Georgescu")', { state: 'detached' });
  check(true, 'admin approved Maria');
  await admin.goto(BASE + '/admin/rapoarte');
  check(await admin.isVisible('text=Venit lunar teoretic'), 'reports page loads');
  await admin.screenshot({ path: SHOTS + 'reports.png', fullPage: true });
  await admin.goto(BASE + '/admin/abonamente');
  check(await admin.isVisible('text=Expirat'), 'subscriptions page shows expired coach');

  // 3. Athlete finds and books.
  const mihai = await as(browser, 'mihai.atlet@demo.test');
  await mihai.goto(BASE + '/antrenori');
  await mihai.selectOption('select[name=sport]', 'tenis');
  await mihai.selectOption('select[name=city]', 'București');
  await mihai.fill('input[name=area]', 'Taberei');
  await mihai.click('button:has-text("Aplică filtrele")');
  await mihai.waitForURL(/area=Taberei/);
  check(await seen(mihai, 'h3:has-text("Maria Georgescu")'), 'athlete finds Maria by sport, city and area');
  await mihai.screenshot({ path: SHOTS + 'search.png', fullPage: true });
  await mihai.click('a:has-text("Vezi profilul")');
  await mihai.waitForSelector('h1:has-text("Maria Georgescu")');
  check(await mihai.isVisible('text=Sub 12 ore'), 'profile shows cancellation terms');
  await mihai.click('a:has-text("Rezervă o ședință")');
  await mihai.waitForSelector('h1:has-text("Rezervă o ședință")');
  const submit = mihai.locator('button:has-text("Trimite cererea")');
  check(await submit.isDisabled(), 'send disabled before choosing slot and terms');
  await mihai.locator('section:has(h2:has-text("2. Ora")) button:not([disabled])').first().click();
  await mihai.check('input[name=agree]');
  await mihai.fill('textarea[name=note]', 'Sunt începător.');
  await mihai.screenshot({ path: SHOTS + 'booking.png', fullPage: true });
  await Promise.all([mihai.waitForURL(/\/rezervari\/\d+\?trimis=1/), submit.click()]);
  const bookingUrl = mihai.url().split('?')[0];
  check(await seen(mihai, 'text=Cerere trimisă.'), 'booking request sent');
  check(!(await mihai.isVisible('text=Trimite recenzia')), 'no review form before completion');

  // 4. Coach confirms, chats, ends (demo) and completes.
  await coach.goto(BASE + '/rezervari');
  check(await seen(coach, 'text=Cereri noi (1)'), 'coach sees 1 new request');
  await coach.locator('li', { hasText: 'Mihai Petrescu' }).locator('button:has-text("Confirmă")').click();
  await coach.waitForSelector('text=Cereri noi (0)');
  await coach.goto(bookingUrl);
  await coach.fill('input[name=body]', 'Salut Mihai! Ne vedem la terenul din parc.');
  await coach.click('form:has(input[name=body]) button:has-text("Trimite")');
  await coach.waitForSelector('li:has-text("Ne vedem la terenul din parc.")');
  check(true, 'coach sends chat message');
  await coach.click('button:has-text("Simulare: încheie ședința acum")');
  await coach.click('button:has-text("Marchează ca finalizată")');
  await coach.waitForSelector('text=Finalizată');
  check(true, 'coach marks session completed');

  // Another user cannot open this booking.
  const ana = await as(browser, 'ana.atlet@demo.test');
  const resp = await ana.goto(bookingUrl);
  check(await ana.isVisible('text=could not be found') || resp.status() === 404, 'other athlete cannot open the booking');

  // 5. Athlete reviews.
  await mihai.goto(bookingUrl);
  check(await mihai.isVisible('li:has-text("Ne vedem la terenul din parc.")'), 'athlete sees coach message');
  await mihai.click('label:has(input[name=rating][value="5"])');
  await mihai.fill('textarea[name=comment]', 'Foarte bună prima ședință!');
  await mihai.click('button:has-text("Trimite recenzia")');
  await mihai.waitForSelector('text=Recenzia ta apare pe profilul antrenorului.');
  check(!(await mihai.isVisible('button:has-text("Trimite recenzia")')), 'review saved, form gone (one per booking)');
  await mihai.screenshot({ path: SHOTS + 'booking-detail.png', fullPage: true });
  await mihai.goto(BASE + '/antrenori?sport=tenis');
  await mihai.click('article:has-text("Maria Georgescu") a:has-text("Vezi profilul")');
  await mihai.waitForSelector('h1:has-text("Maria Georgescu")');
  check(await seen(mihai, 'text=Foarte bună prima ședință!'), 'review shows on coach profile');
  await mihai.screenshot({ path: SHOTS + 'profile.png', fullPage: true });

  // Ana reviews her seeded completed session.
  await ana.goto(BASE + '/rezervari');
  await ana.click('a:has-text("Lasă o recenzie")');
  await ana.click('label:has(input[name=rating][value="4"])');
  await ana.click('button:has-text("Trimite recenzia")');
  await ana.waitForSelector('text=Recenzia ta apare pe profilul antrenorului.');
  check(true, 'ana reviews her completed session');

  // Roles: athlete cannot open admin or coach pages.
  await mihai.goto(BASE + '/admin');
  check(!mihai.url().includes('/admin'), 'athlete redirected away from /admin');
  await anon.goto(BASE + '/cont/profil');
  check(anon.url().endsWith('/login'), 'logged-out user sent to login');

  // Signup works.
  const fresh = await (await browser.newContext()).newPage();
  await fresh.goto(BASE + '/signup?rol=antrenor');
  await fresh.fill('input[name=full_name]', 'Test Antrenor');
  await fresh.fill('input[name=email]', `t${Date.now()}@demo.test`);
  await fresh.fill('input[name=password]', 'parola1234');
  await Promise.all([fresh.waitForURL(/\/cont\/profil/), fresh.click('button:has-text("Creează contul")')]);
  check(true, 'coach signup lands on profile');

  await browser.close();
  console.log(failures ? `\n${failures} FAILURE(S)` : '\nALL PASSED');
  process.exit(failures ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
