/*
 * The calendar of a date field inside a table dialog (Add livestock details,
 * Add vaccination, ...) opened inside the dialog's scrolling body: the
 * registry-widgets date picker (MultiCalendarDatePicker, used for the
 * Ethiopian calendar) places it `absolute` under its field, so near the bottom
 * of the dialog it was cut off. Scrolling the dialog to reach it did not help:
 * the picker closes on any mouse-down outside itself, the dialog's scrollbar
 * included.
 *
 * The picker lives in the @openg2p/registry-widgets package, which these
 * overrides can't replace, so this pins the open calendar to the viewport
 * instead: `position: fixed`, under its field, or above it when there is no
 * room below, kept inside the window, and moved along when the dialog scrolls
 * or the window resizes. The calendar stays where it is in the page, inside
 * the picker, so the picker's own clicks and outside-click closing are
 * unchanged. Calendars outside a table dialog are left alone.
 */

export type Box = { top: number; bottom: number; left: number; right: number };
export type Size = { width: number; height: number };

const GAP = 4;
const MARGIN = 8;
const CALENDAR = '[role="dialog"][aria-label="Calendar"]';
const TABLE_DIALOG = '.dialog-table-modal';

/** Where the calendar goes for a field at `field`: below it, else above it when that fits
 * better, always inside the viewport (MARGIN from its edges). */
export function placeCalendar(field: Box, calendar: Size, viewport: Size): { top: number; left: number } {
    const below = viewport.height - MARGIN - (field.bottom + GAP);
    const above = field.top - GAP - MARGIN;
    let top =
        calendar.height <= below || below >= above
            ? field.bottom + GAP
            : field.top - GAP - calendar.height;
    top = Math.min(top, viewport.height - MARGIN - calendar.height);
    top = Math.max(top, MARGIN);
    let left = Math.min(field.left, viewport.width - MARGIN - calendar.width);
    left = Math.max(left, MARGIN);
    return { top, left };
}

function pin(calendar: HTMLElement): void {
    const field = calendar.previousElementSibling as HTMLElement | null;
    if (!field) return;
    calendar.style.position = 'fixed';
    calendar.style.marginTop = '0';
    const { top, left } = placeCalendar(
        field.getBoundingClientRect(),
        { width: calendar.offsetWidth, height: calendar.offsetHeight },
        { width: window.innerWidth, height: window.innerHeight },
    );
    calendar.style.top = `${top}px`;
    calendar.style.left = `${left}px`;
}

function pinAll(root: ParentNode): void {
    root.querySelectorAll<HTMLElement>(`${TABLE_DIALOG} ${CALENDAR}`).forEach(pin);
}

let installed = false;

/** Watches the page for calendars opening in table dialogs. Once per page; does nothing outside a browser. */
export function installCalendarPopupFix(): void {
    if (installed || typeof window === 'undefined' || typeof MutationObserver === 'undefined') return;
    installed = true;
    const start = () => {
        new MutationObserver((changes) => {
            if (changes.some((change) => change.addedNodes.length)) pinAll(document);
        }).observe(document.body, { childList: true, subtree: true });
        const follow = () => pinAll(document);
        window.addEventListener('scroll', follow, true);
        window.addEventListener('resize', follow);
    };
    if (document.body) start();
    else window.addEventListener('DOMContentLoaded', start, { once: true });
}
