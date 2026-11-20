const fs = require('fs');
const path = require('path');

function walk(dir) {
  let results = [];
  const list = fs.readdirSync(dir);
  list.forEach(file => {
    file = path.join(dir, file);
    const stat = fs.statSync(file);
    if (stat && stat.isDirectory()) results = results.concat(walk(file));
    else if (file.endsWith('.tsx') || file.endsWith('.ts')) results.push(file);
  });
  return results;
}

const faRegex = /[\u0600-\u06FF]/;
const files = walk('frontend/src/components');

const findings = [];

files.forEach(f => {
  const content = fs.readFileSync(f, 'utf8');
  const lines = content.split('\n');
  lines.forEach((line, idx) => {
    if (faRegex.test(line)) {
      const context = [lines[idx-2], lines[idx-1], line, lines[idx+1], lines[idx+2]].filter(Boolean).join(' ');
      if (!context.includes('isEn') && !context.includes('locale') && !context.includes('t(') && !line.trim().startsWith('//') && !line.trim().startsWith('/*') && !line.trim().startsWith('*')) {
        findings.push(`${f}:${idx+1} -> ${line.trim()}`);
      }
    }
  });
});

console.log(`Found ${findings.length} potentially unconditioned Persian strings:`);
findings.forEach(f => console.log(f));
