/* One Week 14, drawn from the same model as the odds (road_to_glory.py): each team scores mu + sigma * N(0,1);
   standings sort on wins, then points for (season + Week 14); the top six are in. */
(function (root) {
  function gauss(rand) {
    var u = 0;
    while (u === 0) u = rand();
    var v = rand();
    return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
  }
  function make(D) {
    var nicks = Object.keys(D.teams);
    function week(rand) {
      var score = {}, wins = {}, pf = {};
      nicks.forEach(function (n) { wins[n] = D.teams[n].wins; pf[n] = D.teams[n].pf; });
      D.schedule.forEach(function (g) {
        var a = g[0], b = g[1];
        score[a] = D.teams[a].mu + D.sigma * gauss(rand);
        score[b] = D.teams[b].mu + D.sigma * gauss(rand);
        pf[a] += score[a]; pf[b] += score[b];
        wins[score[a] > score[b] ? a : b] += 1;
      });
      var order = nicks.slice().sort(function (x, y) { return (wins[y] - wins[x]) || (pf[y] - pf[x]); });
      var inn = {};
      order.slice(0, D.playoffTeams).forEach(function (n) { inn[n] = true; });
      return { score: score, wins: wins, pf: pf, order: order, inn: inn };
    }
    return { week: week };
  }
  root.HuntModel = { make: make, gauss: gauss };
})(typeof window !== 'undefined' ? window : globalThis);
