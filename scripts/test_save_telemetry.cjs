const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(require('node:path').join(__dirname,'../static/core/js/training.js'),'utf8');
const snippet = source.slice(source.indexOf('    function reportSaveFailure('),source.indexOf('    function isSolved('));

test('save telemetry sends only enumerated metadata and ignores delivery errors', async()=>{
    let request;
    const context=vm.createContext({window:{navigator:{onLine:true}},getCsrfToken:()=> 'csrf-fixture',
        fetch:async(url, options)=>{request={url,...options};throw new Error('offline');}});
    vm.runInContext(snippet,context);
    context.reportSaveFailure({id:42,answerValues:{password:'secret-answer'}},'timeout');
    await Promise.resolve();
    assert.deepEqual(JSON.parse(request.body),{code:'timeout',question_id:42,request_id:''});
    assert.equal(request.url,'/feedback/client-error/');
    assert.equal(request.credentials,'same-origin');
    assert.ok(!request.body.includes('secret-answer'));
});

test('offline users are not flooded with additional network requests',()=>{
    const context=vm.createContext({window:{navigator:{onLine:false}},fetch:()=>assert.fail('offline telemetry must be skipped')});
    vm.runInContext(snippet,context);
    context.reportSaveFailure({id:42},'network');
});
