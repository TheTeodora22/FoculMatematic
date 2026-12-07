const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname,'../static/core/js/training.js'),'utf8');
const context = vm.createContext({currentIndex:0, data:{questions:[]}, window:{fmVectorWorkbench:require('../static/core/js/vector-workbench.js')},
    document:{createElement(){return {textContent:'',get innerHTML(){return String(this.textContent ?? '').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');}};}}});
vm.runInContext(source.slice(source.indexOf('    function escapeHtml('), source.indexOf('    document.addEventListener("keydown"')), context);
const rows = JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
let failures = [];
for (const {source,question} of rows) {
    try {
        context.data.questions = [question];
        const html = context.answerHtml(question, null, false);
        assert.ok(typeof html === 'string' && html.length > 0);
        assert.ok(!html.includes('NaN'), 'NaN in rendered exercise');
    } catch (error) {
        failures.push(`${source} (${question.type}/${question.interactive.mode || ''}, ${question.status}): ${error.message}`);
    }
}
if (failures.length) {
    console.error([...new Set(failures)].slice(0,40).join('\n'));
    throw new Error(`${failures.length} of ${rows.length} renderings failed`);
}
console.log(`${rows.length} catalog renderings passed (unsolved and solved).`);
