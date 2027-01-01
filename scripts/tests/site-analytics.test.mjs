import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';

const source = readFileSync(new URL('../../assets/site-analytics.js', import.meta.url), 'utf8');
function visit(href, {disabled = false, existing = []} = {}) {
  const scripts = [...existing];
  const listeners = {};
  const document = {
    scripts, title: 'Public topic | SkillrHub',
    referrer: 'https://search.google.com/search-console?secret=hidden',
    createElement: () => ({}), head: {appendChild: script => scripts.push(script)},
    addEventListener: (name, callback) => { listeners[name] = callback; }
  };
  const window = {location: {href}, 'ga-disable-G-8P22BET45N': disabled};
  const context = vm.createContext({window, document, URL, Date});
  vm.runInContext(source, context);
  return {window, document, listeners, context, scripts};
}

test('initializes once, preserves campaign attribution and strips private URL/referrer data', () => {
  const result = visit('https://skillrhub.com/learn/?year=4&subject=maths&utm_source=google&utm_medium=organic&email=private&token=secret#access_token=secret');
  const commands = result.window.dataLayer.map(args => Array.from(args));
  const configs = commands.filter(args => args[0] === 'config');
  assert.equal(configs.length, 1);
  assert.equal(configs[0][1], 'G-8P22BET45N');
  const values = configs[0][2];
  assert.equal(values.page_location, 'https://skillrhub.com/learn/?utm_source=google&utm_medium=organic&year=4&subject=maths');
  assert.equal(values.page_referrer, 'https://search.google.com/search-console');
  assert.equal(values.allow_google_signals, false);
  assert.equal(values.allow_ad_personalization_signals, false);
  assert.equal(result.scripts.length, 1);
  vm.runInContext(source, result.context);
  assert.equal(result.scripts.length, 1);
  assert.equal(result.window.dataLayer.length, 2);
});

test('does not measure local, QA, disabled or already tagged visits', () => {
  for (const url of ['http://localhost:8000/learn/', 'https://preview.example/learn/', 'https://skillrhub.com/learn/?qa=1', 'https://skillrhub.com/learn/?analytics_off=1']) {
    assert.equal(visit(url).window.dataLayer, undefined);
  }
  assert.equal(visit('https://skillrhub.com/learn/', {disabled: true}).window.dataLayer, undefined);
  const existing = [{src: 'https://www.googletagmanager.com/gtag/js?id=G-8P22BET45N'}];
  assert.equal(visit('https://skillrhub.com/learn/', {existing}).window.dataLayer, undefined);
});

test('records navigation destinations without link text, learner IDs or auth queries', () => {
  const result = visit('https://skillrhub.com/learn/');
  result.listeners.click({target: {closest: () => ({href: 'https://app.skillrhub.com/?learner=private&token=secret'})}});
  const command = Array.from(result.window.dataLayer.at(-1));
  assert.equal(command[0], 'event');
  assert.equal(command[1], 'site_navigation_click');
  assert.equal(command[2].destination_host, 'app.skillrhub.com');
  assert.equal(command[2].destination_path, '/');
  assert.equal(JSON.stringify(command).includes('private'), false);
  assert.equal(JSON.stringify(command).includes('secret'), false);
});


// The homepage retains its own deferred loader rather than duplicating the
// shared site analytics script. Exercise the actual production inline block.
const homeSource = readFileSync(new URL('../../index.html', import.meta.url), 'utf8');
const homeAnalytics = homeSource.match(/<script>\s*\/\* SkillrHub homepage growth tracking \*\/([\s\S]*?)<\/script>/)?.[1];
assert.ok(homeAnalytics, 'homepage analytics script missing');
function homeVisit(href, {disabled = false, navigator = {}} = {}) {
  const scripts = [], listeners = {}, scheduled = [];
  const document = {
    title: 'SkillrHub', referrer: 'https://search.google.com/search-console?secret=hidden',
    readyState: 'complete', createElement: () => ({}),
    head: {appendChild: script => scripts.push(script)},
    addEventListener: (name, fn) => {listeners[name] = fn}
  };
  const window = {location: {href}, navigator, 'ga-disable-G-8P22BET45N': disabled};
  const context = vm.createContext({window, document, URL, Date, setTimeout: fn => scheduled.push(fn)});
  vm.runInContext(homeAnalytics, context);
  return {window, scripts, listeners, scheduled};
}
test('home analytics excludes local, dev, QA, disabled and privacy-opted-out visits', () => {
  for (const href of ['http://127.0.0.1:8000/', 'https://preview.example/',
    'https://skillrhub.com/?qa=1','https://skillrhub.com/?qa_session=1','https://skillrhub.com/?analytics_off=1']) {
    assert.equal(homeVisit(href).window.dataLayer, undefined);
  }
  assert.equal(homeVisit('https://skillrhub.com/', {disabled: true}).window.dataLayer, undefined);
  assert.equal(homeVisit('https://skillrhub.com/', {navigator:{globalPrivacyControl:true}}).window.dataLayer, undefined);
});
test('home analytics retains campaign and conversion events, redacts irrelevant URL data, and initializes one tag', () => {
  const result = homeVisit('https://skillrhub.com/?utm_source=hea&utm_medium=referral&email=private&token=secret#token=secret');
  const queue = result.window.dataLayer.map(args => Array.from(args));
  const config = queue.find(args => args[0] === 'config');
  assert.equal(config[2].page_location,'https://skillrhub.com/?utm_source=hea&utm_medium=referral');
  assert.equal(config[2].page_referrer,'https://search.google.com/search-console');
  assert.equal(config[2].allow_google_signals,false);
  assert.equal(result.scripts.length,0);
  result.listeners.click({target:{closest:() => ({
    href:'https://app.skillrhub.com/?try=1&skill=AC9M3M04&starter=5&token=private',
    dataset:{homeConversion:'practice_trial',homePlacement:'hero'}
  })}});
  const click = Array.from(result.window.dataLayer.at(-1));
  assert.equal(click[1],'homepage_conversion_click');
  assert.equal(click[2].destination,'https://app.skillrhub.com/?try=1&skill=AC9M3M04&starter=5');
  result.scheduled.forEach(fn => fn());
  assert.equal(result.scripts.length,1);
  assert.equal(JSON.stringify(result.window.dataLayer).includes('private'),false);
  assert.equal(JSON.stringify(result.window.dataLayer).includes('secret'),false);
});
test('homepage exposes the actual topic search, free resources and US entry links before browsing', () => {
  assert.match(homeSource, /href="https:\/\/app\.skillrhub\.com\/\?try=1" data-home-conversion="practice_picker_click"/);
  assert.match(homeSource, /id="topic-search"/);
  assert.match(homeSource, /href="#free-learning-resources" data-home-conversion="free_resources_jump"/);
  assert.match(homeSource, /href="\/us-resources\/" data-home-conversion="us_resources"/);
});
