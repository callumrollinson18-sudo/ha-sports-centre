/* Sports Centre v1.3.3 — standalone Home Assistant card, no external JS dependencies. */
(() => {
  "use strict";
  const tag = "sports-centre-card";
  if (customElements.get(tag)) return;
  const make = (name, cls, value) => {
    const el = document.createElement(name);
    if (cls) el.className = cls;
    if (value !== undefined && value !== null) el.textContent = String(value);
    return el;
  };
  const dateOf = x => new Date(x || 0).getTime();
  const aliases=new Map([
    ["man united","manchester united"],["man city","manchester city"],
    ["spurs","tottenham hotspur"],["tottenham","tottenham hotspur"],
    ["wolves","wolverhampton wanderers"],["newcastle","newcastle united"],
    ["brighton","brighton and hove albion"],["west ham","west ham united"],
    ["nottm forest","nottingham forest"],["psg","paris saint germain"]
  ]);
  // Only resolve nicknames within the NHL. Other hockey leagues reuse them.
  const nhlNames=new Map();
  for(const [city,nickname] of [
    ["anaheim","ducks"],["boston","bruins"],["buffalo","sabres"],["calgary","flames"],
    ["carolina","hurricanes"],["chicago","blackhawks"],["colorado","avalanche"],["columbus","blue jackets"],
    ["dallas","stars"],["detroit","red wings"],["edmonton","oilers"],["florida","panthers"],
    ["los angeles","kings"],["minnesota","wild"],["montreal","canadiens"],["nashville","predators"],
    ["new jersey","devils"],["new york","islanders"],["new york","rangers"],["ottawa","senators"],
    ["philadelphia","flyers"],["pittsburgh","penguins"],["san jose","sharks"],["seattle","kraken"],
    ["st louis","blues"],["tampa bay","lightning"],["toronto","maple leafs"],["utah","mammoth"],
    ["vancouver","canucks"],["vegas","golden knights"],["washington","capitals"],["winnipeg","jets"]
  ])nhlNames.set(city+" "+nickname,nickname);
  const competitions={"eng.1":"premier league","eng.2":"championship","eng.3":"league one",
    "eng.4":"league two","eng.5":"national league","eng.fa":"fa cup","eng.league_cup":"league cup",
    "uefa.champions":"champions league","uefa.europa":"europa league",api_nba:"nba",api_nfl:"nfl"};
  function normal(value){
    return String(value||"").normalize("NFD").replace(/\p{M}/gu,"").toLowerCase()
      .replace(/['’]/g,"").replace(/&/g," and ").replace(/[^\p{L}\p{N}]+/gu," ").trim()
      .replace(/\b(?:under|u) *(\d{1,2})\b/g,"u$1")
      .replace(/\b(?:women|womens|ladies)\b/g,"women").replace(/\breserves?\b/g,"reserves");
  }
  // Aliases are scoped to one competition. Never strip arbitrary city names
  // or use a provider's generated three-letter badge as an identity.
  const clubNames=new Map([["nhl",nhlNames]]);
  function clubs(league,rows){
    const names=new Map();
    for(const row of rows.split("|")){
      const [code,city,nickname]=row.trim().split(":");
      for(const alias of [code,city+" "+nickname,nickname])names.set(normal(alias),normal(nickname));
    }
    clubNames.set(league,names);
  }
  clubs("nba","ATL:Atlanta:Hawks|BOS:Boston:Celtics|BKN:Brooklyn:Nets|CHA:Charlotte:Hornets|CHI:Chicago:Bulls|CLE:Cleveland:Cavaliers|DAL:Dallas:Mavericks|DEN:Denver:Nuggets|DET:Detroit:Pistons|GSW:Golden State:Warriors|HOU:Houston:Rockets|IND:Indiana:Pacers|LAC:Los Angeles:Clippers|LAL:Los Angeles:Lakers|MEM:Memphis:Grizzlies|MIA:Miami:Heat|MIL:Milwaukee:Bucks|MIN:Minnesota:Timberwolves|NOP:New Orleans:Pelicans|NYK:New York:Knicks|OKC:Oklahoma City:Thunder|ORL:Orlando:Magic|PHI:Philadelphia:76ers|PHX:Phoenix:Suns|POR:Portland:Trail Blazers|SAC:Sacramento:Kings|SAS:San Antonio:Spurs|TOR:Toronto:Raptors|UTA:Utah:Jazz|WAS:Washington:Wizards");
  clubs("wnba","ATL:Atlanta:Dream|CHI:Chicago:Sky|CON:Connecticut:Sun|DAL:Dallas:Wings|GSV:Golden State:Valkyries|IND:Indiana:Fever|LVA:Las Vegas:Aces|LAS:Los Angeles:Sparks|MIN:Minnesota:Lynx|NYL:New York:Liberty|PHX:Phoenix:Mercury|SEA:Seattle:Storm|WAS:Washington:Mystics|TOR:Toronto:Tempo|POR:Portland:Fire");
  clubs("nfl","ARI:Arizona:Cardinals|ATL:Atlanta:Falcons|BAL:Baltimore:Ravens|BUF:Buffalo:Bills|CAR:Carolina:Panthers|CHI:Chicago:Bears|CIN:Cincinnati:Bengals|CLE:Cleveland:Browns|DAL:Dallas:Cowboys|DEN:Denver:Broncos|DET:Detroit:Lions|GB:Green Bay:Packers|HOU:Houston:Texans|IND:Indianapolis:Colts|JAX:Jacksonville:Jaguars|KC:Kansas City:Chiefs|LV:Las Vegas:Raiders|LAC:Los Angeles:Chargers|LAR:Los Angeles:Rams|MIA:Miami:Dolphins|MIN:Minnesota:Vikings|NE:New England:Patriots|NO:New Orleans:Saints|NYG:New York:Giants|NYJ:New York:Jets|PHI:Philadelphia:Eagles|PIT:Pittsburgh:Steelers|SF:San Francisco:49ers|SEA:Seattle:Seahawks|TB:Tampa Bay:Buccaneers|TEN:Tennessee:Titans|WAS:Washington:Commanders");
  clubs("mlb","ARI:Arizona:Diamondbacks|ATL:Atlanta:Braves|BAL:Baltimore:Orioles|BOS:Boston:Red Sox|CHC:Chicago:Cubs|CWS:Chicago:White Sox|CIN:Cincinnati:Reds|CLE:Cleveland:Guardians|COL:Colorado:Rockies|DET:Detroit:Tigers|HOU:Houston:Astros|KC:Kansas City:Royals|LAA:Los Angeles:Angels|LAD:Los Angeles:Dodgers|MIA:Miami:Marlins|MIL:Milwaukee:Brewers|MIN:Minnesota:Twins|NYM:New York:Mets|NYY:New York:Yankees|ATH:Oakland:Athletics|PHI:Philadelphia:Phillies|PIT:Pittsburgh:Pirates|SD:San Diego:Padres|SF:San Francisco:Giants|SEA:Seattle:Mariners|STL:St Louis:Cardinals|TB:Tampa Bay:Rays|TEX:Texas:Rangers|TOR:Toronto:Blue Jays|WSH:Washington:Nationals");
  clubs("nrl","BRI:Brisbane:Broncos|CAN:Canberra:Raiders|CBY:Canterbury Bankstown:Bulldogs|CRO:Cronulla Sutherland:Sharks|DOL:Redcliffe:Dolphins|GLD:Gold Coast:Titans|MAN:Manly Warringah:Sea Eagles|MEL:Melbourne:Storm|NEW:Newcastle:Knights|NZ:New Zealand:Warriors|NQL:North Queensland:Cowboys|PAR:Parramatta:Eels|PEN:Penrith:Panthers|SOU:South Sydney:Rabbitohs|STI:St George Illawarra:Dragons|SYD:Sydney:Roosters|WST:Wests:Tigers");
  clubs("ipl","CSK:Chennai:Super Kings|DC:Delhi:Capitals|GT:Gujarat:Titans|KKR:Kolkata:Knight Riders|LSG:Lucknow:Super Giants|MI:Mumbai:Indians|PBKS:Punjab:Kings|RR:Rajasthan:Royals|SRH:Sunrisers:Hyderabad|RCB:Royal Challengers:Bengaluru");
  clubNames.get("ipl").delete("hyderabad");
  clubNames.get("ipl").delete("bengaluru");
  clubs("ahl","CHI:Chicago:Wolves|GR:Grand Rapids:Griffins|HER:Hershey:Bears|TOR:Toronto:Marlies|PRO:Providence:Bruins|SYR:Syracuse:Crunch");
  clubs("super league","LEE:Leeds:Rhinos|WIG:Wigan:Warriors|WAR:Warrington:Wolves|CAT:Catalans:Dragons|HUD:Huddersfield:Giants|CAS:Castleford:Tigers|SAL:Salford:Red Devils|LEI:Leigh:Leopards");
  const leagueAliases=new Map([
    ["national basketball association","nba"],["womens national basketball association","wnba"],
    ["women national basketball association","wnba"],["national football league","nfl"],
    ["major league baseball","mlb"],["national hockey league","nhl"],["american hockey league","ahl"],
    ["indian premier league","ipl"],["big bash league","bbl"],["pakistan super league","psl"],
    ["national rugby league","nrl"],["betfred super league","super league"],
    ["united rugby championship","urc"],["guinness six nations","six nations"],["6 nations","six nations"],
    ["efl cup","league cup"],["carabao cup","league cup"],["efl championship","championship"],
    ["efl league one","league one"],["efl league two","league two"],["epl","premier league"]
  ]);
  function competitionKey(m){
    const supplied=normal(m.tournament);
    // Some feeds use a generic league ID even for age or gender divisions.
    if(/\b(women|w|girls|boys|reserves|youth|academy|u\d+|ii|junior)\b/.test(supplied))
      return leagueAliases.get(supplied)||supplied;
    let name=normal(competitions[m.league]||supplied||m.league).replace(/ regular season$/,"");
    if(m.sport==="football")name=name.replace(/^(uefa|english) /,"");
    return leagueAliases.get(name)||name;
  }
  function teamKey(team,m){
    let name=normal(team?.name);
    if(!name||/^(tbd|tba|unknown|to be (decided|determined|announced)|winner|loser)$/.test(name))return "";
    if(m.sport==="football"){
      name=name.replace(/\b(fc|afc|f c)\b/g," ").replace(/\butd\b/g,"united").trim().replace(/ +/g," ");
      return aliases.get(name)||name;
    }
    const league=competitionKey(m);
    const names=clubNames.get(league);
    if(names){
      name=name.replace(/^ny /,"new york ").replace(/^la /,"los angeles ").replace(/^saint louis /,"st louis ");
      if(league==="ipl")name=name.replace("royal challengers bangalore","royal challengers bengaluru");
      return names.get(name)||name;
    }
    if(m.sport==="rugby_union")return name.replace(/ (rfc|rugby football club)$/,"");
    return name;
  }
  function countryKey(m){
    if(m.sport==="nhl" && competitionKey(m)==="nhl")return "North America";
    if(m.league.startsWith("eng."))return "England";
    if(m.league.startsWith("uefa."))return "Europe";
    return m.country;
  }
  const countries=new Map([
    ["united states of america","usa"],["united states","usa"],["us","usa"],["u s a","usa"],
    ["eng","england"],["aus","australia"],["nz","new zealand"],["uk","united kingdom"],
    ["world","international"],["can","canada"],["ind","india"],["fra","france"],["ger","germany"]
  ]);
  function regionKey(m){
    const country=normal(countryKey(m));
    const region=countries.get(country)||country;
    const league=competitionKey(m);
    if(["nba","wnba","nfl","mlb","ahl"].includes(league)&&["usa","canada","north america"].includes(region))return "north america";
    if(league==="nrl"&&["australia","australia and new zealand"].includes(region))return "australia";
    if(["champions league","europa league","six nations"].includes(league)&&region==="international")return "europe";
    return region;
  }
  function combineFeeds(sources,preferences,previous){
    const groups=[],index=new Map(),byId=new Map(),priorIds=new Map();
    for(const game of previous.values()){
      for(const id of game.sourceIds||[game.id])priorIds.set(id,game.id);
    }
    const account=m=>/^(api_|pro_)/.test(m.league);
    // Expand initials only when one full team in that competition supplies
    // them. A shared prefix or a badge abbreviation alone is insufficient.
    const entries=[],initials=new Map();
    const scope=(m,name)=>JSON.stringify([m.sport,competitionKey(m),name]);
    const protectedName=/\b(women|w|girls|boys|reserves|youth|academy|u\d+|ii|junior|b)\b/;
    for(const source of sources)for(const raw of source.matches||[]){
      const m=raw.sport==="nhl"?{...raw,observed:source.updated,pp_running:raw.pp_running&&!source.stale}:raw;
      const names=[teamKey(m.home,m),teamKey(m.away,m)];
      for(const name of names){
        if(protectedName.test(name))continue;
        const words=name.split(" ");
        if(words.length<3)continue;
        const abbr=words.map(word=>word[0]).join("");
        const key=scope(m,abbr);
        initials.set(key,initials.has(key)&&initials.get(key)!==name?null:name);
      }
      entries.push({m,source,names});
    }
    for(const item of entries){
      const {m,names}=item,start=dateOf(m.start);
      const [home,away]=names.map((name,i)=>{
        const raw=m[i?"away":"home"].name;
        return /^[A-Z]{3,6}$/.test(raw)?initials.get(scope(m,name))||name:name;
      });
      const key=JSON.stringify([m.sport,competitionKey(m),home,away]);
      const candidates=index.get(key)||[];
      const compatible=preferences.merge!==false && home && away && start && home!==away ?
        candidates.filter(group=>group.every(({m:other})=>
          m.league!==other.league && (account(m)||account(other)) && !(m.league.startsWith("pro_")&&other.league.startsWith("pro_")) &&
          (!regionKey(m)||!regionKey(other)||regionKey(m)===regionKey(other)) &&
          Math.abs(start-dateOf(other.start))<=15*60000)):[];
      if(compatible.length===1)compatible[0].push(item);
      else{
        const group=[item];
        groups.push(group);
        candidates.push(group);
        index.set(key,candidates);
      }
    }
    // Do not reuse an ID if a previously merged fixture has split into two.
    const owners=new Map(),current=new Map();
    for(const group of groups)for(const {m} of group){
      current.set(m.id,group);
      const id=priorIds.get(m.id);
      if(id)owners.set(id,owners.has(id)&&owners.get(id)!==group?null:group);
    }
    const matches=groups.map(group=>{
      const base=group.find(x=>!account(x.m))||group[0];
      const rank=({m,source})=>[
        preferences.failover!==false && source.stale?0:1,
        ({final:3,live:2,scheduled:1})[m.state]||0,
        Number.isInteger(m.home.score)&&Number.isInteger(m.away.score)?1:0,
        preferences.prefer_free!==false&&!account(m)?1:0,
        dateOf(source.updated)||0
      ];
      group.sort((a,b)=>{
        const l=rank(a),r=rank(b);
        for(let i=0;i<l.length;i++)if(l[i]!==r[i])return r[i]-l[i];
        return 0;
      });
      const best=group[0].m;
      const sourceIds=group.map(x=>x.m.id);
      const prior=sourceIds.map(id=>priorIds.get(id)).find(id=>owners.get(id)===group&&(!current.has(id)||current.get(id)===group));
      const id=preferences.merge!==false&&prior?prior:base.m.id;
      for(const {m} of group)byId.set(m.id,{id,best:best.id,m});
      if(group.length===1)return id===best.id?best:{...best,id,sourceIds};
      const result={...best,id,sourceIds,league:base.m.league,leagues:group.map(x=>x.m.league)};
      result.country=countryKey(base.m)||group.find(x=>x.m.country)?.m.country;
      if(preferences.supplement!==false){
        for(const side of ["home","away"]){
          const teams=group.map(x=>x.m[side]);
          result[side]={...best[side],logo:teams.find(t=>t.logo)?.logo||"",
            red_cards:teams.find(t=>t.red_cards!=null)?.red_cards};
        }
        if(best.sport==="cricket")result.innings=group.find(x=>x.m.innings?.length)?.m.innings;
        result.lines=[...new Set(group.flatMap(x=>x.m.lines||[]))];
        result.league_logo=group.find(x=>x.m.league_logo)?.m.league_logo;
      }
      return result;
    });
    // API-Sports emits synthetic score changes. Keep only the selected score
    // feed's updates and retain detailed goal/card events from the other feed.
    const seen=new Map(),goals=new Set();
    const scoreKey=e=>JSON.stringify([e.match_id,e.match?.match(/\d+\s*[–-]\s*\d+/)?.[0].replace(/\D+/g,"-")||e.match]);
    const events=sources.flatMap(s=>s.events||[]).flatMap(e=>{
      const link=byId.get(e.match_id);
      if(!link || (link.best!==e.match_id && (e.kind==="SCORE UPDATE"||preferences.supplement===false)))return [];
      const event={...e,match_id:link.id};
      if(e.kind==="GOAL")goals.add(scoreKey(event));
      if(e.clock && (e.player||e.team)){
        const side=["home","away"].find(k=>link.m[k].name===e.team||link.m[k].short===e.team);
        const key=JSON.stringify([link.id,e.kind,side||normal(e.team),normal(e.player),normal(e.clock),scoreKey(event)]);
        if(seen.has(key)&&seen.get(key)!==e.match_id)return [];
        seen.set(key,e.match_id);
      }
      return [event];
    }).sort((a,b)=>dateOf(b.observed)-dateOf(a.observed));
    return {matches,events:events.filter(e=>e.kind!=="SCORE UPDATE"||!goals.has(scoreKey(e)))};
  }
  const ukDay = x => new Intl.DateTimeFormat("en-CA", {year:"numeric",month:"2-digit",day:"2-digit",timeZone:"Europe/London"}).format(new Date(x));
  const priority = (m,today,now) => {
    if (m.state==="live") return 0;
    if (dateOf(m.start) && ukDay(m.start)===today) return m.state==="scheduled"?1:2;
    if (m.state==="scheduled" && dateOf(m.start)>=now) return 3;
    if (m.state==="other") return 5;
    return 4;
  };
  const timeText = x => x ? new Intl.DateTimeFormat("en-GB", {hour:"2-digit", minute:"2-digit", timeZone:"Europe/London"}).format(new Date(x)) : "—";
  const dateText = x => x ? new Intl.DateTimeFormat("en-GB", {weekday:"short", day:"numeric", month:"short", timeZone:"Europe/London"}).format(new Date(x)) : "";
  const scores = m => [m.home?.score ?? "–", m.away?.score ?? "–"];
  const isBadgeURL = url => /^\/sports_centre_badges\/[a-f0-9]{64}$/.test(url) || isWebURL(url);
  const isWebURL = x => { try { return new URL(x).protocol === "https:"; } catch { return false; } };
  // NHL score feeds supply abbreviations but usually omit the club palette.
  const nhlColours = {
    ANA:"FC4C02", BOS:"FFB81C", BUF:"003087", CAR:"CC0000", CBJ:"002654",
    CGY:"C8102E", CHI:"CF0A2C", COL:"6F263D", DAL:"006847", DET:"CE1126",
    EDM:"FF4C00", FLA:"C8102E", LAK:"A2AAAD", MIN:"154734", MTL:"AF1E2D",
    NJD:"CE1126", NSH:"FFB81C", NYI:"00539B", NYR:"0038A8", OTT:"C52032",
    PHI:"F74902", PIT:"FCB514", SEA:"68A2B9", SJS:"006D75", STL:"002F87",
    TBL:"002868", TOR:"00205B", UTA:"6CACE4", VAN:"00205B", VGK:"B4975A",
    WPG:"041E42", WSH:"C8102E"
  };
  const sorted = matches => {
    const now=Date.now(), today=ukDay(now);
    return [...matches].sort((a,b) => {
    const rank = priority(a,today,now) - priority(b,today,now);
    if (rank) return rank;
    if (a.state===b.state && a.state==="final") return dateOf(b.start)-dateOf(a.start);
    return dateOf(a.start)-dateOf(b.start);
  }); };
  class SportsCentreCard extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({mode:"open"});
      this._filter = "all";
      this._mainPage = 0;
      this._sideIndex = 0;
      this._signature = "";
      this._tickerSignature = "";
      this._sources = [];
      this._matches = [];
      this._events = [];
      this._news = [];
      this._flashIds = new Set();
      this._built = false;
      this._featureIndex=0;
      this._goals=[];
      this._announced=new Set();
      this._favourites=new Set();
    }
    setConfig(config) {
      this._config = {title:"Sports Centre", page_size:10, rotation_seconds:12, ...config};
      this._mainPage = 0; this._sideIndex = 0;
      if (!this._built) this._build();
      this._storage="sports-centre:favourites:"+JSON.stringify([config.title,config.entities,config.favourites]);
      this._favourites=new Set(config.favourites||[]);
      try{
        const local=JSON.parse(localStorage.getItem(this._storage));
        if(Array.isArray(local))this._favourites=new Set(local);
      }catch{}
      this._sections();
      this._teamSignature=null;
      this._tv.checked=!!config.tv_mode;
      this._shell.classList.toggle("tv",this._tv.checked);
      this._goals=[];
      this._showGoal();
      this._title.textContent = this._config.title;
      this._title.title="Sports Centre v1.3.3";
      this._signature = "";
      this._sync();
      this._startTimer();
    }
    static getStubConfig() {return {title:"Sports Centre", page_size:10, rotation_seconds:12};}
    set hass(hass) {this._hass = hass; this._sync();}
    getCardSize() {return 13;}
    getGridOptions() {return {columns:"full", rows:12, min_rows:8};}
    connectedCallback(){this._startTimer();}
    disconnectedCallback(){
      this._goals=[];
      if(this._built)this._showGoal();
      clearInterval(this._featureTimer);clearInterval(this._timer); clearInterval(this._clockTimer);}
    _startTimer() {
      clearInterval(this._timer); clearInterval(this._clockTimer);
      if (!this.isConnected || !this._config) return;
      clearInterval(this._featureTimer);
      this._featureTimer=setInterval(()=>{
        if(!this._hasRendered||this._pin||this._goal)return;
        this._featureIndex++;
        this._feature(this._filtered());
      },Math.max(5,Number(this._config.featured_seconds)||15)*1000);
      this._timer = setInterval(()=> {if(this._hidden.has("scoreboard"))return;this._sideIndex++; this._renderSidebar();}, Math.max(6, Number(this._config.rotation_seconds)||12)*1000);
      this._clockTimer = setInterval(()=>this._updateClock(),1000);
      this._updateClock();
    }
    _build() {
      this._built = true;
      this.shadowRoot.innerHTML = `
<style>
:host{display:block;--bg:#101927;--surface:#172437;--surface2:#1d2d43;--line:#2f4158;--muted:#a2b4c9;--ink:#f5f8fc;--accent:#5de3bd;font-family:Inter,Roboto,Arial,sans-serif}
*{box-sizing:border-box} button{font:inherit;color:inherit;cursor:pointer} button:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
.shell{background:var(--bg);color:var(--ink);border-radius:14px;overflow:hidden;border:1px solid var(--line);min-height:520px;display:flex;flex-direction:column}
.shell:fullscreen{border:0;border-radius:0;overflow:auto;padding:clamp(0px,1vw,20px)}
.header{display:flex;flex-wrap:wrap;align-items:center;gap:14px;padding:20px 24px;border-bottom:1px solid var(--line);background:#142033}
.brand{font-size:clamp(22px,2.2vw,32px);font-weight:800;letter-spacing:-.045em;margin:0;line-height:1}
.strap{color:var(--muted);font-size:12px;margin-top:6px}
.tabs{display:flex;flex-wrap:wrap;max-width:100%;gap:4px;background:#0e1825;border:1px solid var(--line);border-radius:9px;padding:3px;margin-left:auto}
.tab{border:0;background:none;padding:8px 14px;border-radius:6px;color:var(--muted);font-weight:650;font-size:13px}
.tab.active{background:var(--surface2);color:var(--ink)}
.clock{font-size:20px;font-weight:700;font-variant-numeric:tabular-nums;white-space:nowrap}
.full{border:1px solid var(--line);background:transparent;border-radius:7px;padding:8px 10px;color:var(--muted);font-size:14px}
.layout{display:grid;grid-template-columns:minmax(0,2.05fr) minmax(245px,1fr);gap:14px;padding:14px;flex:1}
.main,.sidebar,.events{background:var(--surface);border:1px solid var(--line);border-radius:10px;overflow:hidden}
.main-head,.side-head,.event-head{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:13px 16px;border-bottom:1px solid var(--line)}
.main-head strong,.side-head strong,.event-head strong{font-size:13px;letter-spacing:.02em}
.meta{color:var(--muted);font-size:12px;white-space:nowrap}
.live-dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--accent);margin-right:6px}
.hero{min-height:116px;background:linear-gradient(105deg,#214055,#233248 55%,#1b3842);padding:14px 16px;border-bottom:1px solid var(--line)}
.hero-top{display:flex;justify-content:space-between;color:#b8d5e4;font-size:12px;font-weight:700;margin-bottom:10px}
.hero-game{display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1fr);align-items:center;gap:16px;text-align:center}
.hero-team{display:flex;flex-direction:column;align-items:center;gap:6px;min-width:0;font-weight:700;font-size:clamp(13px,1.5vw,18px)}
.hero-team img{width:42px;height:42px;object-fit:contain}
.hero-score{font-variant-numeric:tabular-nums;font-size:clamp(32px,4vw,54px);font-weight:800;letter-spacing:-.08em;white-space:nowrap}
.hero-status{font-size:12px;color:var(--accent);font-weight:700;letter-spacing:.02em}
.group{color:#9fb2c9;background:#1a2a3e;padding:7px 14px;font-size:11px;font-weight:700;letter-spacing:.05em;text-transform:uppercase}
.match{display:grid;grid-template-columns:minmax(0,1fr) minmax(58px,auto) minmax(0,1fr) 66px;align-items:center;gap:8px;padding:9px 14px;min-height:42px;border-bottom:1px solid #25364b;font-size:13px}
.match:last-child{border-bottom:0}.team{display:flex;gap:7px;align-items:center;min-width:0}.team.away{justify-content:flex-end;text-align:right}.team span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.team img{width:21px;height:21px;object-fit:contain;flex:none}.score{text-align:center;background:#0f1b29;color:var(--ink);padding:5px 8px;border-radius:5px;font-size:16px;font-weight:780;white-space:nowrap;font-variant-numeric:tabular-nums}
.status{font-size:11px;text-align:right;color:var(--muted);font-weight:650;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.status.live{color:var(--accent)}
.flash .score,.flash .side-score,.flash .hero-score{animation:scoreflash 2.8s ease-out}@keyframes scoreflash{0%,25%{background:#5de3bd;color:#092f32;box-shadow:0 0 16px #5de3bd99}100%{box-shadow:none}}
.paging{display:flex;align-items:center;justify-content:center;gap:10px;padding:10px;color:var(--muted);font-size:12px}
.nav{background:none;border:1px solid var(--line);padding:4px 12px;border-radius:5px}.nav:disabled{opacity:.3;cursor:default}
.sidebar{display:flex;flex-direction:column}.side-head{align-items:flex-start}.side-head strong{display:block;color:#e0f0fc;font-size:15px}
.side-sub{font-size:11px;color:var(--muted);margin-top:4px}.side-match{padding:13px 14px;border-bottom:1px solid var(--line);display:grid;grid-template-columns:minmax(0,1fr) auto;gap:6px;align-items:center}
.side-name{display:flex;gap:8px;align-items:center;min-width:0;font-size:13px;font-weight:650}.side-name img{width:23px;height:23px;object-fit:contain}.side-name span{overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
.side-score{background:#0f1b29;border-radius:4px;min-width:34px;padding:4px 8px;text-align:center;font-variant-numeric:tabular-nums;font-size:17px;font-weight:800}.side-status{grid-column:1/-1;text-align:right;font-size:11px;color:var(--muted)}.side-status.live{color:var(--accent)}.side-progress{display:flex;gap:4px;padding:12px 14px;flex-wrap:wrap;margin-top:auto}.side-progress span{height:3px;width:16px;border-radius:2px;background:var(--line)}.side-progress span.active{background:var(--accent)}
.events{margin:0 14px 14px}.event{display:grid;grid-template-columns:80px 105px minmax(0,1fr) minmax(0,1fr);gap:10px;align-items:center;padding:9px 16px;border-bottom:1px solid var(--line);font-size:13px}.event:last-child{border:0}.event-kind{font-weight:800;font-size:11px;color:var(--accent)}.event-kind.red{color:#ff8b85}.event-kind.yellow{color:#f4cf70}.event-clock,.event-detail{color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.event-match{font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ticker{display:flex;align-items:stretch;background:#0c3540;min-height:43px;border-top:1px solid #35616a;margin-top:auto}.ticker-label{background:var(--accent);color:#132d35;font-size:11px;font-weight:850;letter-spacing:.07em;padding:0 14px;display:flex;align-items:center;white-space:nowrap}.ticker-window{overflow:hidden;position:relative;flex:1;display:flex;align-items:center}.ticker-track{display:flex;width:max-content;animation:marquee var(--duration,65s) linear infinite;white-space:nowrap;will-change:transform}.ticker-set{display:flex;align-items:center;gap:30px;padding-right:30px}.ticker-item{font-size:13px;color:#e9f8f6;font-weight:650}.ticker-source{font-size:11px;color:#91d3c5;margin-right:8px}.ticker-window:hover .ticker-track{animation-play-state:paused}@keyframes marquee{to{transform:translateX(-50%)}}
.notice{color:#f2c577;font-size:12px;padding:7px 16px;background:#292a28;border-top:1px solid #4b4631}.notice:empty{display:none}
.empty{color:var(--muted);font-size:14px;padding:24px;text-align:center}
@media(prefers-reduced-motion:reduce){.ticker-track{animation:none}.ticker-window{overflow:auto}}
@media(max-width:700px){.layout{grid-template-columns:1fr}.header{padding:15px 12px;gap:10px}.tabs{margin-left:0;order:3;width:100%;justify-content:space-around}.clock{margin-left:auto}.event{grid-template-columns:60px 88px minmax(0,1fr);gap:4px;padding:9px}.event-detail{grid-column:3}.match{padding:8px;gap:4px;grid-template-columns:minmax(0,1fr) minmax(48px,auto) minmax(0,1fr) 42px}.team img{width:17px;height:17px}.full{display:none}.sidebar{max-height:none}}
.controls{display:flex;align-items:center;gap:10px;flex-wrap:wrap;padding:10px 14px;background:#101c2c;font-size:13px}
.controls select,.controls summary,.pin,.tv-button{background:#1d3047;color:var(--ink);border:1px solid #38516b;border-radius:7px;padding:8px;font:inherit;cursor:pointer}
.controls select{max-width:100%;flex:1;min-width:135px}
.controls label{display:flex;align-items:center;gap:5px;cursor:pointer;min-height:34px}
.controls input{accent-color:var(--accent);width:16px;height:16px}
details[open]{width:100%}.choices{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));max-height:210px;overflow:auto;background:var(--surface);padding:6px}
.hero{background:linear-gradient(110deg,var(--home),transparent 48%),linear-gradient(250deg,var(--away),transparent 48%),#112137}
.hero-top,.league,.group{display:flex;align-items:center;gap:6px}
.league img,.group img,.team img,.hero-team img,.side-name img{background:#eff5fb;border-radius:50%;padding:2px;object-fit:contain;flex:none}
.league img,.group img{width:22px;height:22px}.team img,.side-name img{width:26px;height:26px}
.hero-team img{width:clamp(52px,6vw,76px);height:clamp(52px,6vw,76px);padding:5px;box-shadow:0 5px 18px #0004}
.hero-team{overflow-wrap:anywhere}.hero-score{white-space:nowrap}.hero-game{gap:6px}
.pin{margin-left:auto;font-size:11px;white-space:nowrap}
.match,.side-match{width:100%;text-align:left;background:transparent;border:0;border-bottom:1px solid var(--line)}
.match:hover,.side-match:hover{background:#22354c}
.match:focus-visible,.side-match:focus-visible{outline-offset:-3px}
button[aria-pressed=true]{background:#16444a;box-shadow:inset 3px 0 var(--accent)}
.star{color:#ffd574;margin-right:3px}
.banner{position:fixed;z-index:1000;bottom:calc(22px + env(safe-area-inset-bottom));left:50%;transform:translateX(-50%);width:min(92vw,490px);pointer-events:none}
.goal{display:flex;align-items:center;gap:14px;padding:15px;border-radius:10px;background:#0b2532;color:white;border:1px solid var(--accent);box-shadow:0 8px 32px #0007;font-weight:700}
.goal b,.ticker-label{background:var(--accent);color:#092337;letter-spacing:.1em;font-weight:900}
.goal b{padding:7px;border-radius:5px}.ticker-label{transform:skew(-9deg);margin-left:-5px;padding-left:20px}.ticker-source{color:var(--accent);text-transform:uppercase}
.tv .match,.tv .side-name,.tv .event,.tv .ticker-item,.tv .status{font-size:clamp(16px,1.25vw,26px)}
.tv .score,.tv .side-score{font-size:clamp(21px,1.6vw,32px)}.tv .hero-score{font-size:clamp(36px,5vw,90px)}
@media(max-width:520px){.controls{gap:6px;padding:8px;font-size:12px}.controls select{width:100%;flex-basis:100%}.tv-button{margin-left:auto}.team{gap:4px}.team img{width:21px;height:21px}.hero{padding:10px}.hero-top{font-size:11px}.match{padding:8px 5px}.hero-score{font-size:28px}.group{font-size:10px}}
@media(prefers-reduced-motion:no-preference){.goal,.hero-game.changed{animation:arrive .36s ease-out}@keyframes arrive{from{opacity:.25;transform:translateY(6px)}}}
@media(prefers-reduced-motion:reduce){*{animation:none!important}}
.badge-text{display:grid;place-items:center;flex:none;width:26px;height:26px;background:#dce9f6;color:#162c45;clip-path:polygon(0 0,100% 0,94% 74%,50% 100%,6% 74%);font:800 9px/1 Arial,sans-serif;padding-bottom:3px}
.hero-team .badge-text{width:clamp(52px,6vw,76px);height:clamp(52px,6vw,76px);font-size:17px}
@media(max-width:520px){.team .badge-text{width:21px;height:21px;font-size:8px}}
.sections{display:flex;gap:6px;flex-wrap:wrap;padding:0 14px 10px;background:#101c2c;font-size:12px}
.sections button{padding:7px 10px}.sections [aria-expanded=false]{color:var(--muted);border-style:dashed}
.hide-scoreboard .sidebar,.hide-events #events,.hide-fixtures .matchlist,.hide-fixtures .paging{display:none}
.hide-scoreboard .layout{grid-template-columns:minmax(0,1fr)}.hide-fixtures{min-height:0}.hide-fixtures .main{align-self:start}
.indicator,.dismissal{display:inline-flex;align-items:center;gap:3px;flex:none;font-size:11px;font-weight:850;line-height:1.4}
.dismissal:before{content:"";width:.85em;height:1.25em;border-radius:2px;background:#ff4353;border:1px solid #ff939d}
.indicator{padding:1px 5px;border-radius:4px;background:#f6ce75;color:#192132}
.PP{background:#65e7bd}.PK{background:#ff9799}.EN{background:#b8cafc}
.situation{grid-column:1/-1;display:flex;justify-content:center;gap:12px;color:var(--muted);font-size:13px;font-weight:700;font-variant-numeric:tabular-nums}
.hero .situation{margin-top:8px}.pp-clock{color:var(--accent)}
.tv :is(.indicator,.dismissal,.situation){font-size:16px}
.team:has(.indicator),.team:has(.dismissal){flex-wrap:wrap;row-gap:3px}
.team:has(.indicator) span,.team:has(.dismissal) span{max-width:100%}
@media(max-width:520px){.sections{padding:0 8px 8px}.sections button{flex:1;padding:7px 3px}.match:has(.situation) .status{white-space:normal}}
.match.multisport .status{white-space:normal;overflow-wrap:anywhere}
.match.multisport .score{font-size:14px;padding-inline:4px}
@media(max-width:520px){.multisport .hero-score{font-size:24px}.tabs .tab{padding:7px 9px}}
.race-only .sections,.race-only .controls details,.race-only .ticker{display:none}
.racing .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr));gap:12px;margin-top:10px}
.racing article{border:1px solid var(--line);padding:12px;border-radius:9px;background:#101c2c}
.racing article:first-child{background:linear-gradient(135deg,#18384b,#142333)}
.racing h3{margin:0 0 8px;font-size:17px}.racing article div{padding:5px 0;border-top:1px solid var(--line);font-size:13px;font-variant-numeric:tabular-nums}
.racing:empty{display:none}.racing{padding:14px;line-height:1.65;overflow-wrap:anywhere}.racing strong{color:#5ce0bb}.innings{grid-column:1/-1;font-size:12px;line-height:1.6;color:#bbd7ed;text-align:center;overflow-wrap:anywhere}
.cricket .hero-status{max-width:145px;white-space:normal;overflow-wrap:anywhere}
.hero .cricket .hero-score{font-size:clamp(18px,3vw,32px)}
.match.cricket{grid-template-columns:minmax(0,1fr) auto minmax(0,1fr)}
.match.cricket .status{grid-column:1/-1;text-align:center}
.side-status{overflow-wrap:anywhere}
</style>
<section class="shell">
  <div class="header"><div><h2 class="brand"></h2><div class="strap"></div></div>
    <div class="tabs" role="group" aria-label="Filter by sport"></div>
    <div class="clock"></div><button class="full" title="Toggle fullscreen" aria-label="Toggle fullscreen">⛶</button>
  </div>
  <div class="controls">
    <select aria-label="Competition"></select>
    <label><input type="checkbox" class="live-only">Live only</label>
    <details><summary>★ Favourites</summary><div class="choices"></div></details>
    <label class="tv-button"><input type="checkbox" class="tv-mode">TV mode</label>
  </div>
  <nav class="sections" aria-label="Dashboard sections"></nav>
  <div class="banner" role="status" aria-live="polite"></div>
  <section class="racing events"></section>
  <div class="layout">
    <div class="main"><div class="main-head"><strong>Match centre</strong><span class="meta"></span></div><div class="hero"></div><div id="fixtures" class="matchlist"></div><div class="paging"></div></div>
    <aside id="scoreboard" class="sidebar"><div class="side-head"><div><strong></strong><div class="side-sub"></div></div><button class="nav side-next" aria-label="Next competition">›</button></div><div class="side-list"></div><div class="side-progress"></div></aside>
  </div>
  <section id="events" class="events"><div class="event-head"><strong>Latest match events</strong><span class="meta">Live feed</span></div><div class="event-list"></div></section>
  <div class="notice"></div>
  <div class="ticker"><span class="ticker-label">LATEST</span><div class="ticker-window"><div class="ticker-track"></div></div></div>
</section>`;
      const $ = x=>this.shadowRoot.querySelector(x);
      this._shell=$(".shell");this._title=$(".brand");this._strap=$(".strap");this._clock=$(".clock");
      this._meta=$(".main-head .meta");this._hero=$(".hero");this._rows=$(".matchlist");this._paging=$(".paging");
      this._sideTitle=$(".side-head strong");this._sideSub=$(".side-sub");this._sideList=$(".side-list");this._sideProgress=$(".side-progress");
      this._eventList=$(".event-list");this._notice=$(".notice");this._racing=$(".racing");this._track=$(".ticker-track");
      this._league=$("select");
      this._live=$(".live-only");
      this._tv=$(".tv-mode");
      this._choices=$(".choices");
      this._banner=$(".banner");
      this._league.onchange=this._live.onchange=()=>this._resetView();
      this._tv.onchange=()=>this._shell.classList.toggle("tv",this._tv.checked);
      this._tabs=$(".tabs");
      this._tabs.onclick=event=>{
        const btn=event.target.closest(".tab");
        if(!btn)return;
        this._filter=btn.dataset.filter;
        this._league.value="";
        this._options();
        this._resetView();
      };
      $(".side-next").addEventListener("click",()=>{this._sideIndex++;this._renderSidebar();});
      $(".full").addEventListener("click",async()=>{
        try {if(document.fullscreenElement) await document.exitFullscreen();else await this._shell.requestFullscreen();}catch{}
      });
      this._updateClock();
    }
    _sections(){
      const key="sports-centre:sections:"+JSON.stringify([this._config.title,this._config.entities]);
      let hidden=[];
      try{hidden=JSON.parse(localStorage.getItem(key))||[];}catch{}
      this._hidden=new Set(Array.isArray(hidden)?hidden:[]);
      const bar=this.shadowRoot.querySelector(".sections");
      bar.replaceChildren();
      for(const [id,label] of [["fixtures","Fixtures"],["scoreboard","Scoreboard"],["events","Events"]]){
        const button=make("button","nav");
        const sync=()=>{
          const open=!this._hidden.has(id);
          button.textContent=label+(open?" ▾":" ▸");
          button.setAttribute("aria-expanded",String(open));
          button.setAttribute("aria-controls",id);
          this._shell.classList.toggle("hide-"+id,!open);
        };
        button.onclick=()=>{
          if(this._hidden.has(id))this._hidden.delete(id);
          else this._hidden.add(id);
          try{localStorage.setItem(key,JSON.stringify([...this._hidden]));}catch{}
          sync();
          this._render();
        };
        sync();
        bar.append(button);
      }
    }
    _updateClock(){
      if(this._clock)this._clock.textContent=timeText(new Date().toISOString());
      this.shadowRoot.querySelectorAll(".pp-clock").forEach(el=>this._tickPowerPlay(el));
    }
    _tickPowerPlay(el){
      const elapsed=Math.max(0,Math.floor((Date.now()-Number(el.dataset.start))/1000));
      const remaining=Number(el.dataset.seconds)-Math.min(20,elapsed);
      el.textContent=remaining>0?"PP "+Math.floor(remaining/60)+":"+String(remaining%60).padStart(2,"0"):"";
    }
    _situation(parent,m){
      if(m.state!=="live" || m.sport!=="nhl" || (!m.strength&&!m.pp_seconds))return;
      const line=make("div","situation");
      if(m.strength)line.append(make("span","",m.strength));
      if(m.pp_seconds){
        const timer=make("span","pp-clock");
        timer.dataset.seconds=m.pp_seconds;
        timer.dataset.start=m.pp_running && m.observed ? dateOf(m.observed) : Infinity;
        this._tickPowerPlay(timer);
        line.append(timer);
      }
      parent.append(line);
    }

    _sync(){
      if(!this._built||!this._hass)return;
      const states=Object.values(this._hass.states).filter(s=>s.attributes?.sports_centre===true && (!this._config.entities?.length || this._config.entities.includes(s.entity_id)));
      const signature=states.map(s=>s.entity_id+":"+s.last_updated).join("|");
      if(signature===this._signature && this._hasRendered)return;
      this._signature=signature; this._hasRendered=true;
      const sources=states.map(s=>s.attributes);
      // During a reload older sensors can still advertise a previous selection.
      const latest=states.filter(s=>s.attributes.selected_competitions && s.state!=="unavailable")
        .reduce((best,s)=>!best || Date.parse(s.last_updated)>Date.parse(best.last_updated)?s:best,null);
      const selected=latest?.attributes.selected_competitions;
      if(selected && !this._config.entities?.length){
        const byLeague=new Map(sources.map(s=>[s.competition,s]));
        this._sources=Object.entries(selected).map(([competition,info])=>{
          const source=byLeague.get(competition);
          return {...(source||{pending:true}),...info,competition};
        });
        if(byLeague.has("news"))this._sources.push(byLeague.get("news"));
      }else{
        this._sources=sources;
      }
      this._sportTabs();
      const previous=new Map(this._matches.map(m=>[m.id,m]));
      const merged=combineFeeds(this._sources,latest?.attributes.provider_preferences||sources[0]?.provider_preferences||{},previous);
      this._matches=merged.matches;
      this._flashIds=new Set(this._matches.filter(m=>{const old=previous.get(m.id);return old && m.state==="live" && old.state==="live" && scores(old).join(":")!==scores(m).join(":");}).map(m=>m.id));
      this._events=merged.events;
      this._news=this._sources.flatMap(s=>s.headlines||[]);
      this._names=Object.fromEntries(this._sources.map(s=>[s.competition,s.competition_name]));
      this._options();
      if(this._goal&&!this._matches.some(m=>JSON.stringify([m.id,...scores(m)])===this._goal.key))this._showGoal();
      this._detectGoals(previous);
      this._render();
      this._flashIds.clear();
    }
    _resetView(){
      this._mainPage=this._sideIndex=this._featureIndex=0;
      this._pin=null;
      this._goals=[];
      this._showGoal();
      this._render();
    }
    _accept(m){
      return (this._filter==="all" || m.sport===this._filter) &&
        (!this._league.value || m.league===this._league.value || m.leagues?.includes(this._league.value)) &&
        (!this._live.checked || m.state==="live");
    }
    _filtered(){return sorted(this._matches.filter(m=>this._accept(m)));}
    _sourceSport(source){
      const legacy={nhl:"nhl",nba:"basketball",wnba:"basketball",mlb:"baseball",
                    nfl:"american_football",cricket:"cricket",rugby:"rugby_union"};
      return source.sport || source.matches?.[0]?.sport || legacy[source.competition] || "football";
    }
    _sportTabs(){
      const names={football:"Football",nhl:"NHL",basketball:"Basketball",baseball:"Baseball",
                   american_football:"American football",cricket:"Cricket",rugby_union:"Rugby union"};
      const sports=new Map([["all","All sports"]]);
      for(const source of this._sources){
        if(!source.competition || source.competition==="news")continue;
        const sport=this._sourceSport(source);
        sports.set(sport,names[sport]||source.sport_name||sport);
      }
      if(this._sources.some(s=>s.competition==="api_hockey"))sports.set("nhl","Ice hockey");
      if(!sports.has(this._filter)){
        this._filter="all";
        this._league.value="";
      }
      const signature=JSON.stringify([...sports]);
      if(signature===this._sportSignature)return;
      this._sportSignature=signature;
      this._tabs.replaceChildren();
      for(const [sport,title] of sports){
        const button=make("button","tab",title);
        button.type="button";
        button.dataset.filter=sport;
        this._tabs.append(button);
      }
    }
    _options(){
      for(const button of this._tabs.children){
        const active=button.dataset.filter===this._filter;
        button.classList.toggle("active",active);
        button.setAttribute("aria-pressed",String(active));
      }
      const leagues=this._sources.filter(s=>s.competition && s.competition!=="news" &&
        (this._filter==="all" || this._sourceSport(s)===this._filter));
      const key=this._league.value;
      this._league.replaceChildren(new Option("All competitions",""));
      for(const s of leagues)this._league.add(new Option(s.competition_name,s.competition));
      if(leagues.some(s=>s.competition===key))this._league.value=key;

      const teams=new Set(this._matches.flatMap(m=>[m.home.name,m.away.name]));
      teams.delete("TBD");
      const names=[...new Set([...teams,...this._favourites])].sort();
      const signature=JSON.stringify(names);
      if(signature===this._teamSignature)return;
      this._teamSignature=signature;
      this._choices.replaceChildren();
      for(const name of names){
        const label=make("label"), box=make("input");
        box.type="checkbox";
        box.checked=this._favourites.has(name);
        box.onchange=()=>{
          if(box.checked)this._favourites.add(name);
          else this._favourites.delete(name);
          try{localStorage.setItem(this._storage,JSON.stringify([...this._favourites]));}catch{}
          this._featureIndex=0;
          this._render();
        };
        label.append(box,document.createTextNode(name));
        this._choices.append(label);
      }
      if(!names.length)this._choices.textContent="Waiting for teams";
    }
    _favourite(m){
      return this._favourites.has(m.home.name)||this._favourites.has(m.away.name);
    }
    _feature(games){
      const pinned=games.find(m=>m.id===this._pin);
      if(!pinned)this._pin=null;
      const goal=games.find(m=>m.id===this._goal?.id);
      const live=games.filter(m=>m.state==="live");
      const favourites=live.filter(m=>this._favourite(m));
      const pool=favourites.length?favourites:live;
      const match=pinned||goal||(pool.length?pool[this._featureIndex%pool.length]:games[0]);
      this._renderHero(match);
    }
    _pinButton(row,m){
      row.type="button";
      row.setAttribute("aria-pressed",String(this._pin===m.id));
      row.title=this._pin===m.id?"Unpin match":"Pin match";
      row.onclick=()=>{
        this._pin=this._pin===m.id?null:m.id;
        this._render();
      };
      return row;
    }
    _detectGoals(previous){
      if(this._config.goal_alerts===false)return;
      for(const m of this._matches){
        if(!["football","nhl"].includes(m.sport))continue;
        const old=previous.get(m.id);
        if(!old || !this._accept(m) || !["live","final"].includes(m.state))continue;
        if(old.state!=="live" && !(old.state==="scheduled" && m.state==="live"))continue;
        const teams=["home","away"].filter(side=>{
          const before=old.state==="scheduled"?0:old[side].score;
          return Number.isInteger(before)&&Number.isInteger(m[side].score)&&m[side].score>before;
        });
        if(!teams.length)continue;
        const key=JSON.stringify([m.id,...scores(m)]);
        if(this._announced.has(key))continue;
        this._announced.add(key);
        this._goals.push({id:m.id,key,teams:teams.map(side=>m[side].name).join(" & ")});
      }
      if(!this._goal)this._showGoal();
    }
    _showGoal(){
      clearTimeout(this._goalTimer);
      this._banner.replaceChildren();
      this._goal=null;
      while(this.isConnected && this._goals.length){
        const goal=this._goals.shift();
        const m=this._matches.find(x=>x.id===goal.id);
        if(!m || !this._accept(m) || JSON.stringify([m.id,...scores(m)])!==goal.key)continue;
        this._goal=goal;
        const text=make("div","goal");
        text.append(make("b","","GOAL"),make("span","",goal.teams+" · "+m.home.short+" "+scores(m).join("–")+" "+m.away.short+" · "+this._matchTime(m)));
        this._banner.append(text);
        this._goalTimer=setTimeout(()=>{this._showGoal();this._feature(this._filtered());},7000);
        break;
      }
    }
    _competition(m){
      const title=m.tournament||this._names[m.league]||m.league;
      const country=countryKey(m);
      return country&&!title.includes(country)?title+" · "+country:title;
    }
    _leagueLabel(m,label,cls){
      const el=make("span",cls,label);
      const url=m.league_logo;
      if(isBadgeURL(url)){
        const logo=make("img");
        logo.alt="";
        logo.src=url;
        logo.onerror=()=>logo.remove();
        el.prepend(logo);
      }
      return el;
    }

    _innings(parent,m){
      const lines=m.innings||m.lines;
      if(!lines?.length)return;
      const summary=make("div","innings");
      for(const line of lines)summary.append(make("div","",line));
      parent.append(summary);
    }
    _matchTime(m){
      if(m.state==="scheduled")return timeText(m.start);
      if(m.sport==="cricket")return m.status||m.state;
      if(m.state==="live"&&m.league.startsWith("api_")&&m.clock)return m.clock;
      if(m.state==="live")return m.status||m.clock||"LIVE";
      if(m.state==="final")return ["football","nhl"].includes(m.sport)?"FT":m.status||"Final";
      return m.status||"—";
    }
    _team(team,cls){
      const el=make("div",cls);
      const label=team?.name||"TBD";
      const override=this._config.badge_overrides?.[label];
      const alternatives=Array.isArray(team?.alternate_logos)?team.alternate_logos:[];
      const local=typeof override==="string" && override.startsWith("/local/")?override:null;
      const urls=[...new Set([local||override,team?.logo,...alternatives].filter(url=>isBadgeURL(url)||(local&&url===local)))];
      const initials=String(team?.short||label).slice(0,3).toUpperCase();
      const fallback=make("i","badge-text",initials);
      fallback.setAttribute("aria-hidden","true");
      el.append(fallback);
      if(urls.length){
        const img=make("img");
        img.alt="";
        img.loading="lazy";
        img.onerror=()=>{
          if(urls.length)img.src=urls.shift();
          else img.replaceWith(fallback);
        };
        img.src=urls.shift();
        fallback.replaceWith(img);
      }
      const name=make("span","",label);
      name.title=label;
      if(this._favourites.has(label))name.prepend(make("b","star","★"));
      el.append(name);
      if(team?.red_cards>0){
        const cards=make("b","dismissal",team.red_cards>1?"×"+team.red_cards:"");
        cards.title=team.red_cards+(team.red_cards===1?" red card":" red cards");
        cards.setAttribute("role","img");
        cards.setAttribute("aria-label",cards.title);
        el.append(cards);
      }
      const labels={PP:"Power play",PK:"Penalty kill",DP:"Delayed penalty",EN:"Empty net"};
      for(const code of team?.indicators||[]){
        if(!Object.hasOwn(labels,code))continue;
        const tag=make("b","indicator "+code,code);
        tag.title=labels[code];
        tag.setAttribute("aria-label",tag.title);
        el.append(tag);
      }
      return el;
    }
    _render(){
      if(!this._hasRendered)return;
      const games=this._filtered();const live=games.filter(m=>m.state==="live").length;
      const allLive=this._matches.filter(m=>m.state==="live").length;
      this._strap.textContent=allLive?allLive+" matches live • UK time":"Fixtures, results and live scores • UK time";
      this._meta.textContent=live?live+" LIVE · "+games.length+" fixtures":games.length+" fixtures";
      this._feature(games);
      this._renderMain(games); this._renderSidebar(); this._renderEvents(); this._renderTicker();
      const visible=this._sources.filter(s=>s.competition!=="news" &&
        (!this._league.value||s.competition===this._league.value) &&
        (this._filter==="all"||this._sourceSport(s)===this._filter));
      const racing=visible.length===1 && visible[0].competition==="api_f1" ? visible[0] : null;
      this._shell.classList.toggle("race-only",!!racing);
      this._racing.replaceChildren();
      if(racing){
        this._racing.append(make("strong","","Formula 1 · Schedule and rankings"));
        const lines=this._live.checked?["Live timing unavailable. Turn off Live only for the schedule."]:
          racing.racing?.length?racing.racing:["No sessions available."];
        const grid=make("div","grid");
        let panel;
        for(const line of lines){
          if(!panel || ["Drivers","Constructors"].includes(line) || / · (Race|Qualifying|Qualification)$/i.test(line)&&!/^\d{4}-/.test(line)){
            panel=make("article","");
            panel.append(make("h3","",line));
            grid.append(panel);
          }else panel.append(make("div","",line));
        }
        this._racing.append(grid);
      }
      for(const el of this.shadowRoot.querySelectorAll(".layout,#events"))
        el.style.display=racing?"none":"";
      const warnings=this._sources.filter(s=>s.competition==="api_f1"?!!racing:visible.includes(s)||s.competition==="news")
        .filter(s=>s.stale||s.backup)
        .map(s=>s.competition_name+" · "+(s.stale?(s.error||"Unavailable")+(s.updated?" (last known data)":""):s.backup));
      this._notice.textContent=!this._sources.length?"No Sports Centre sensors found. Add the Sports Centre integration, then reload.":warnings.join(" | ");
    }
    _renderHero(m){
      this._hero.replaceChildren();
      if(!m){
        const waiting=this._sources.some(s=>s.pending &&
          (this._filter==="all"||this._sourceSport(s)===this._filter) &&
          (!this._league.value||s.competition===this._league.value));
        this._hero.append(make("div","empty",waiting?"Waiting for the selected sport’s sensors.":"No matches available in this selection."));
        return;
      }
      const colour=(team,fallback)=>{
        const hex=team.color || (m.sport==="nhl" && nhlColours[team.short]);
        return /^[0-9a-f]{6}$/i.test(hex)?"#"+hex+"66":fallback;
      };
      this._hero.style.setProperty("--home",colour(m.home,"#20629680"));
      this._hero.style.setProperty("--away",colour(m.away,"#13766780"));
      this._hero.classList.toggle("multisport",!["football","nhl"].includes(m.sport));
      const top=make("div","hero-top");
      top.append(this._leagueLabel(m,this._competition(m),"league"),
        this._pinButton(make("button","pin",this._pin===m.id?"Unpin":"Pin"),m),make("span","",m.state==="live"?"LIVE":dateText(m.start)));
      const game=make("div","hero-game"+(this._flashIds.has(m.id)?" flash":""));const mid=make("div");
      const score=scores(m);mid.append(make("div","hero-score",m.state==="scheduled"?timeText(m.start):score.join(" – ")),make("div","hero-status",m.state==="scheduled"?dateText(m.start):this._matchTime(m)));
      game.classList.toggle("cricket",m.sport==="cricket");
      game.classList.toggle("changed",this._featuredId!==m.id);
      this._featuredId=m.id;
      game.append(this._team(m.home,"hero-team"),mid,this._team(m.away,"hero-team"));this._hero.append(top,game);this._situation(this._hero,m);this._innings(this._hero,m);
    }
    _renderMain(games){
      const count=Math.max(4,Math.min(30,Number(this._config.page_size)||10)); const pages=Math.max(1,Math.ceil(games.length/count));
      this._mainPage=Math.min(this._mainPage,pages-1);this._rows.replaceChildren();this._paging.replaceChildren();
      let previous="";
      for(const m of games.slice(this._mainPage*count,(this._mainPage+1)*count)){
        const group=this._competition(m)+" · "+dateText(m.start);
        if(group!==previous){this._rows.append(this._leagueLabel(m,group,"group"));previous=group;}
        const row=make("button","match"+(this._flashIds.has(m.id)?" flash":"")), result=make("span","score",scores(m).join("–"));
        const status=make("span","status "+m.state,this._matchTime(m));status.title=m.status||"";
        row.classList.toggle("cricket",m.sport==="cricket");
        row.classList.toggle("multisport",!["football","nhl"].includes(m.sport));
        row.append(this._team(m.home,"team"),result,this._team(m.away,"team away"),status);this._situation(row,m);this._innings(row,m);this._rows.append(this._pinButton(row,m));
      }
      if(!games.length)this._rows.append(make("div","empty",this._live.checked?"No live games. Turn off Live only to see all fixtures.":"Waiting for fixtures."));
      const prev=make("button","nav","‹");prev.disabled=this._mainPage===0;prev.setAttribute("aria-label","Previous matches");prev.addEventListener("click",()=>{this._mainPage--;this._renderMain(games);});
      const next=make("button","nav","›");next.disabled=this._mainPage>=pages-1;next.setAttribute("aria-label","Next matches");next.addEventListener("click",()=>{this._mainPage++;this._renderMain(games);});
      this._paging.append(prev,make("span","","Page "+(this._mainPage+1)+" of "+pages),next);
    }
    _renderSidebar(){
      if(this._hidden.has("scoreboard"))return;
      if(!this._built||!this._hasRendered)return;
      const all=this._filtered();const liveLeagues=new Set(all.filter(m=>m.state==="live").map(m=>m.league)); 
      const leagues=[...new Set(all.map(m=>m.league))].sort((a,b)=>Number(liveLeagues.has(b))-Number(liveLeagues.has(a)));
      const panels=[];
      for(const league of leagues){const games=all.filter(m=>m.league===league);for(let i=0;i<games.length;i+=5)panels.push({league,games:games.slice(i,i+5),page:i/5+1,total:Math.ceil(games.length/5)});}
      this._sideList.replaceChildren();
      if(this._panelIndex!==this._sideIndex){
        if(!matchMedia("(prefers-reduced-motion: reduce)").matches)
          this._sideList.animate([{opacity:.4,transform:"translateY(6px)"},{opacity:1,transform:"none"}],{duration:350});
        this._panelIndex=this._sideIndex;
      }this._sideProgress.replaceChildren();
      if(!panels.length){this._sideTitle.textContent="Scoreboard";this._sideSub.textContent="No fixtures";return;}
      const index=this._sideIndex%panels.length,p=panels[index];
      this._sideTitle.replaceChildren(this._leagueLabel(p.games[0],p.games.every(m=>this._competition(m)===this._competition(p.games[0]))?this._competition(p.games[0]):this._names[p.league]||p.league,"league"));this._sideSub.textContent="Scoreboard "+(p.page)+" / "+p.total+" · "+(index+1)+"/"+panels.length;
      for(const m of p.games){const row=make("button","side-match"+(this._flashIds.has(m.id)?" flash":""));for(const t of [m.home,m.away]){row.append(this._team(t,"side-name"),make("span","side-score",t.score??"–"));}row.append(make("div","side-status "+m.state,(m.state==="scheduled"?dateText(m.start)+" ":"")+this._matchTime(m)));this._situation(row,m);this._innings(row,m);this._sideList.append(this._pinButton(row,m));}
      for(let i=0;i<Math.min(panels.length,28);i++)this._sideProgress.append(make("span",i===index?"active":""));
    }
    _renderEvents(){
      const map=new Set(this._filtered().map(m=>m.id));
      const events=this._events.filter(e=>map.has(e.match_id));
      this._eventList.replaceChildren();
      for(const e of events.slice(0,5)){const row=make("div","event"), cls=e.kind==="RED CARD"?"red":e.kind==="YELLOW CARD"?"yellow":"";
        row.append(make("span","event-clock",e.clock||"—"),make("span","event-kind "+cls,e.kind),make("span","event-match",e.match||""),make("span","event-detail",[e.team,e.player].filter(Boolean).join(" · ")||"Score changed"));this._eventList.append(row);}
      if(!events.length)this._eventList.append(make("div","empty","Match events will appear as games happen."));
    }
    _renderTicker(){
      const map=new Set(this._filtered().map(m=>m.id));
      const events=this._events.filter(e=>map.has(e.match_id));
      const news=(this._league.value||this._live.checked)?[]:this._news.filter(n=>this._filter==="all"||(n.sport||(n.source==="ESPN NHL"?"nhl":"football"))===this._filter);
      const items=[...events.slice(0,8).map(e=>({label:e.kind,title:[e.match,e.team,e.player,e.clock].filter(Boolean).join(" · ")})),...news.slice(0,14).map(n=>({label:n.source,title:n.title}))];
      if(!items.length)items.push({label:"Sports Centre",title:"Waiting for the latest match updates and headlines."});
      const sig=JSON.stringify(items);
      if(sig===this._tickerSignature)return;
      this._tickerSignature=sig;this._track.replaceChildren();
      for(let i=0;i<2;i++){const group=make("div","ticker-set");if(i)group.setAttribute("aria-hidden","true");for(const item of items){const el=make("span","ticker-item");el.append(make("span","ticker-source",item.label),document.createTextNode(item.title+"  •"));group.append(el);}this._track.append(group);}
      const chars=items.reduce((sum,x)=>sum+x.title.length+x.label.length,0);this._track.style.setProperty("--duration",Math.max(20,Math.round(chars/12))+"s");
    }
  }
  customElements.define(tag,SportsCentreCard);
  window.customCards=window.customCards||[];
  window.customCards.push({type:tag,name:"Sports Centre",description:"Live multi-sport scoreboards, match events and headlines."});
})();
