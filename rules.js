/* BookNook, with its latency bullet replaced by a single editable line.
   G1-03 and G1-09 from skills/joistgate/scripts/gate1_brd.py. */
function checkLine(line) {
  const word = String.raw`[\p{L}\p{N}_]`;
  const start = '(?<!'+word+')', end = '(?!'+word+')';
  function pattern(source, insensitive=true) {
    // Python's Unicode word, decimal digit and whitespace sets differ from JS's.
    if (insensitive) source=source.replace(/i/g,'[iİı]');
    return new RegExp(source.replaceAll('\\w',word.slice(1,-1)).replaceAll('\\d','\\p{Nd}')
      .replaceAll('\\s','[\\p{White_Space}\\x1c-\\x1f]'),insensitive?'iu':'u');
  }
  const latency = n => pattern('p\\s?'+n+'[^\\n]{0,60}?\\d+(\\.\\d+)?\\s?(ms|s)'+end);
  const measured=pattern(
    '(?<![\\w.])\\d+(?:[.,]\\d+)?\\s*(?:[%٪]|(?:ms|s|sec(?:onds?)?|minutes?|mins?|hours?|hrs?|days?|'+
    'req/s|requests?(?:/s| per second)?|users?|[kmgt]i?b|bytes?|rps|tps|'+
    '(?:ملي|مللي|ميلي|ميللي)\\s+ثانية|ثواني?|ثانية|دقائق|دقيقة|ساعات|ساعة|أيام|ايام|يوم)(?![\\w/]))'+
    '|(?:[<>]=?|[≤≥])\\s*\\d'+ '|' +start+'(?:أقل|اقل|أكثر|اكثر|أكبر|اكبر)\\s+من\\s+\\d'+
    '|'+start+'(?:لا\\s+يتجاوز|لا\\s+تتجاوز|على\\s+الأقل|على\\s+الأكثر)\\s+\\d');
  const english=pattern(start+'(fast|quick|quickly|scalable|user[- ]friendly|easy[- ]to[- ]use|secure|robust|seamless|seamlessly|intuitive|performant)'+end);
  const arabic=pattern(start+'(?:[وفبلك])?(?:ال)?(سريعة?|بسرعة|آمنة?|مرنة?|قابلة? للتوسع|سهلة? الاستخدام|بديهية?|سلسة?|قوية?|عالية? الأداء|موثوقة?|فعالة?|ممتازة?)'+end,false);
  let vague='';
  for(const raw of line.split(/[\r\n\v\f\x1c-\x1e\x85\u2028\u2029]/u)){
    const s=raw.replace(/^[\p{White_Space}\x1c-\x1f]+|[\p{White_Space}\x1c-\x1f]+$/gu,'');
    if(!s||s.startsWith('#')||s.includes('vague-ok')||measured.test(s))continue;
    const m=english.exec(s)||arabic.exec(s);
    if(m){vague=m[1];break}
  }
  return {missing:[95,99].filter(n=>!latency(n).test(line)),vague};
}
if(typeof module!=='undefined')module.exports=checkLine;
