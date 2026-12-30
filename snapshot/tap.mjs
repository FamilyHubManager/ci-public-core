export function passes(log) {
    const count = key => {
      const values = [...log.matchAll(new RegExp('^# ' + key + ' ([0-9]+)$','gm'))];
      return values.length === 1 ? Number(values[0][1]) : -1;
    };
    if (count('tests') < 1 || count('pass') !== count('tests') ||
        ['skipped','todo','fail','cancelled'].some(key => count(key) !== 0) ||
        /❌|⚠|^not ok |# (SKIP|TODO)/m.test(log)) return 0;
    return count('pass');
}
