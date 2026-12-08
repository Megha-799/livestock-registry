// Web Mercator for the map widget, in pixels of a world 256 * 2^zoom wide.

export const TILE = 256;

export const project = (lat: number, lon: number, zoom: number) => {
    const world = TILE * 2 ** zoom;
    const sin = Math.min(Math.max(Math.sin((lat * Math.PI) / 180), -0.9999), 0.9999);
    return { x: ((lon + 180) / 360) * world, y: (0.5 - Math.log((1 + sin) / (1 - sin)) / (4 * Math.PI)) * world };
};

export const unproject = (x: number, y: number, zoom: number) => {
    const world = TILE * 2 ** zoom;
    const lon = (x / world) * 360 - 180;
    const lat = (Math.atan(Math.sinh(Math.PI * (1 - (2 * y) / world))) * 180) / Math.PI;
    return { lat, lon: ((((lon + 180) % 360) + 360) % 360) - 180 };
};

/**
 * The view that shows a box [west, south, east, north] whole in a map of
 * width x height pixels: its centre, at the closest zoom from maxZoom down to
 * minZoom where it fits with a margin.
 */
export function fitBox(
    [west, south, east, north]: [number, number, number, number],
    width: number,
    height: number,
    minZoom: number,
    maxZoom: number,
) {
    let zoom = Math.floor(maxZoom);
    for (; zoom > minZoom; zoom--) {
        const a = project(north, west, zoom);
        const b = project(south, east, zoom);
        if (b.x - a.x <= width * 0.9 && b.y - a.y <= height * 0.9) break;
    }
    const a = project(north, west, zoom);
    const b = project(south, east, zoom);
    return { center: unproject((a.x + b.x) / 2, (a.y + b.y) / 2, zoom), zoom };
}
