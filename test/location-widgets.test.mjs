import assert from 'node:assert/strict';
import test from 'node:test';
import { boundaryUnits, featureUnits, loadBoundaries, unitAt } from '../ui/staff-ui/overrides/src/oan/widgets/boundaries.ts';

const square = [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]];
const hole = [[3, 3], [7, 3], [7, 7], [3, 7], [3, 3]];

test('points in a hole and outside the country do not acquire a geographic unit', () => {
  const units = featureUnits({type:'FeatureCollection',features:[
    {properties:{pcode:'A'},geometry:{type:'Polygon',coordinates:[square,hole]}},
  ]});
  assert.equal(unitAt(units, 2, 2)?.properties.pcode, 'A');
  assert.equal(unitAt(units, 5, 5), null);
  assert.equal(unitAt(units, 20, 20), null);
});

test('multipolygon islands retain the source administrative identity', () => {
  const units = featureUnits({type:'FeatureCollection',features:[
    {properties:{pcode:'islands'},geometry:{type:'MultiPolygon',coordinates:[[square],[square.map(([x,y])=>[x+20,y])]]}},
  ]});
  assert.equal(unitAt(units, 2, 22)?.properties.pcode, 'islands');
  assert.equal(unitAt(units, 2, 15), null);
});

test('quantized TopoJSON with reversed arcs decodes geographic coordinates', () => {
  const units = boundaryUnits({type:'Topology',transform:{scale:[1,1],translate:[30,5]},
    arcs:[[[0,0],[10,0],[0,10],[-10,0],[0,-10]]],
    objects:{woreda:{geometries:[{type:'Polygon',arcs:[[-1]],properties:{pcode:'topology'}}]}}});
  assert.equal(unitAt(units, 7, 32)?.properties.pcode, 'topology');
  assert.equal(unitAt(units, 2, 2), null);
});

test('authenticated boundary reads are shared and a failed read can recover', async () => {
  const original = globalThis.fetch;
  let calls = 0;
  globalThis.fetch = async (url, options) => {
    calls++;
    assert.equal(options.credentials, 'include');
    return calls === 1 ? {ok:false,status:503} : {ok:true,json:async()=>({type:'FeatureCollection',features:[]})};
  };
  try {
    await assert.rejects(loadBoundaries('/verification-boundary'), /503/);
    const one = loadBoundaries('/verification-boundary');
    const two = loadBoundaries('/verification-boundary');
    assert.equal(one, two);
    assert.deepEqual(await one, []);
    assert.equal(calls, 2);
  } finally { globalThis.fetch = original; }
});

test('a chosen region, woreda or kebele gives the area the map shows', async () => {
  const { unitsOf, extent } = await import('../ui/staff-ui/overrides/src/oan/widgets/boundaries.ts');
  const box = (x, y) => [[x, y], [x + 1, y], [x + 1, y + 1], [x, y + 1], [x, y]];
  const units = featureUnits({type:'FeatureCollection',features:[
    {properties:{pcode:'ET0101'},geometry:{type:'Polygon',coordinates:[box(38, 9)]}},
    {properties:{pcode:'ET0102'},geometry:{type:'Polygon',coordinates:[box(40, 11)]}},
    {properties:{pcode:'ET0201'},geometry:{type:'Polygon',coordinates:[box(35, 5)]}},
  ]});
  // A region: every woreda under it.
  assert.deepEqual(extent(unitsOf(units, 'ET01')), [38, 9, 41, 12]);
  // A woreda: itself.
  assert.deepEqual(extent(unitsOf(units, 'ET0201')), [35, 5, 36, 6]);
  // A kebele (no polygons): the woreda it lies in.
  assert.deepEqual(extent(unitsOf(units, 'ET010203')), [40, 11, 41, 12]);
  // The country: all of it.
  assert.deepEqual(extent(unitsOf(units, 'ET')), [35, 5, 41, 12]);
  // An unknown id or none: no area, so the map stays where it is.
  assert.equal(extent(unitsOf(units, 'KE01')), null);
  assert.equal(extent(unitsOf(units, '')), null);
});

test('the map fits a chosen area whole, as close as it can', async () => {
  const { fitBox, project } = await import('../ui/staff-ui/overrides/src/oan/widgets/mercator.ts');
  const width = 600, height = 420;
  const fits = (b, zoom) => {
    const a = project(b[3], b[0], zoom), c = project(b[1], b[2], zoom);
    return c.x - a.x <= width * 0.9 && c.y - a.y <= height * 0.9;
  };
  for (const b of [[38, 9, 39, 10], [33, 3.4, 48, 15], [38.7, 9.0, 38.72, 9.02]]) {
    const view = fitBox(b, width, height, 5, 15);
    assert.ok(view.zoom >= 5 && view.zoom <= 15);
    if (view.zoom > 5) assert.ok(fits(b, view.zoom), `fits at ${view.zoom}`);
    if (view.zoom < 15) assert.ok(!fits(b, view.zoom + 1), `closest zoom for ${b}`);
    assert.ok(Math.abs(view.center.lon - (b[0] + b[2]) / 2) < 1e-6);
    assert.ok(view.center.lat > b[1] && view.center.lat < b[3]);
  }
  // A tiny area stops at the pin zoom.
  assert.equal(fitBox([38.7, 9.0, 38.7001, 9.0001], width, height, 5, 15).zoom, 15);
  // The whole country fits at the widget's minimum zoom of 5.
  assert.equal(fitBox([32.9, 3.3, 48.1, 15.0], width, height, 5, 15).zoom, 5);
});
