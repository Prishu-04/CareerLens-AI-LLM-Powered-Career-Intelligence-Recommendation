// Build-time only. Keep the public derivatives out of the function dependency graph.
const fs = require('node:fs');
const { join } = require('node:path');
const { gunzipSync } = require('node:zlib');
const { createHash } = require('node:crypto');
const manifest = require('./manifest.json');
const output = join(__dirname, '..', 'public', 'occupations-data');
const files = ['catalog.json', 'ratings.csv'].map(name => {
  const data = gunzipSync(fs.readFileSync(join(__dirname, `${name}.gz`)), { maxOutputLength: 16 << 20 });
  if (createHash('sha256').update(data).digest('hex') !== manifest.sha256[name]) {
    throw new Error(`Invalid O*NET snapshot: ${name}`);
  }
  return [name, data];
});
fs.mkdirSync(output, {recursive: true});
for (const [name, data] of files) fs.writeFileSync(join(output, name), data);
console.log(`Verified O*NET ${manifest.occupations} occupations, ${manifest.ratings} ratings`);
