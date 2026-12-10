import assert from 'node:assert/strict';
import test from 'node:test';
import { installCalendarPopupFix, placeCalendar } from '../ui/staff-ui/overrides/src/oan/widgets/calendarPopup.ts';

const viewport = { width: 1280, height: 800 };
const calendar = { width: 280, height: 320 };
const field = (top, left = 600) => ({ top, bottom: top + 30, left, right: left + 220 });

test('the calendar opens under its field when there is room', () => {
  assert.deepEqual(placeCalendar(field(200), calendar, viewport), { top: 234, left: 600 });
});

test('a field near the bottom of the window opens its calendar above it, not cut off', () => {
  // The Registration date field at the bottom of the Add livestock details dialog.
  const placed = placeCalendar(field(700), calendar, viewport);
  assert.equal(placed.top, 700 - 4 - 320);
  assert.ok(placed.top + calendar.height <= viewport.height);
});

test('the calendar always stays inside the window', () => {
  const small = { width: 400, height: 300 };
  for (const [top, left] of [[10, 10], [150, 300], [280, 390]]) {
    const placed = placeCalendar(field(top, left), calendar, small);
    assert.ok(placed.top >= 8 && placed.left >= 8, JSON.stringify(placed));
    assert.ok(placed.left + calendar.width <= small.width - 8 || placed.left === 8, JSON.stringify(placed));
  }
  assert.equal(placeCalendar(field(200, 1200), calendar, viewport).left, 1280 - 8 - 280);
});

test('the page watcher does nothing outside a browser', () => {
  assert.doesNotThrow(() => installCalendarPopupFix());
});
