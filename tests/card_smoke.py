"""Optional browser checks with Playwright and system Chromium, no live feeds."""
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

card = Path(__file__).parents[1] / "custom_components/sports_centre/www/sports-centre-card.js"
with sync_playwright() as engine:
    browser = engine.chromium.launch(executable_path=which("chromium"))
    page = browser.new_page(viewport={"width": 375, "height": 850})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.route("**/*", lambda route: route.fulfill(content_type="text/html", body="<body></body>"))
    page.goto("http://dashboard.test")
    page.clock.install()
    page.add_script_tag(path=str(card))
    page.evaluate("""() => {
        window.card = document.createElement("sports-centre-card");
        document.body.append(card);
        card.setConfig({});
        let revision = 0;
        window.update = (a,b) => {
            const team = (name,score) => ({name,short:name.slice(0,3),score,color:"0044bb"});
            const match = (league,name,score,state="live") => ({
                id:name,league,state,sport:league==="nhl"?"nhl":"football",
                start:"2026-12-26T15:00Z",home:team(name,score),away:team("Visitors",0)
            });
            const sensor = (league,matches) => ({
                entity_id:league,last_updated:++revision,
                attributes:{sports_centre:true,competition:league,competition_name:league,matches}
            });
            card.hass={states:{
                football:sensor("eng.1",[match("eng.1","Everton",a),match("eng.1","Hull",b),
                    match("eng.1","Spurs",null,"scheduled")]),
                ice:sensor("nhl",[match("nhl","Bruins",0)])
            }};
        };
        update(1,0);
    }""")
    hero = page.locator(".hero")
    banner = page.locator(".banner")
    assert "Everton" in hero.inner_text() and not banner.inner_text()
    page.clock.fast_forward(15100)
    assert "Hull" in hero.inner_text()
    page.locator("summary").click()
    page.locator(".choices label", has_text="Bruins").click()
    page.locator("summary").click()
    assert "Bruins" in hero.inner_text()
    page.evaluate("update(2,0)")
    assert "Everton" in banner.inner_text() and "Everton" in hero.inner_text()
    page.clock.fast_forward(7100)
    assert not banner.inner_text() and "Bruins" in hero.inner_text()
    page.locator(".match", has_text="Everton").click()
    page.evaluate("update(2,1)")
    assert "Hull" in banner.inner_text() and "Everton" in hero.inner_text()
    page.clock.fast_forward(7100)
    page.evaluate("update(2,1); update(2,0); update(2,1)")
    assert not banner.inner_text()
    page.locator(".pin").click()
    assert "Bruins" in hero.inner_text()
    page.locator("select").select_option("eng.1")
    assert page.locator(".match").count() == 3
    page.locator(".live-only").check()
    assert page.locator(".match").count() == 2
    page.locator("[data-filter=nhl]").click()
    assert page.locator(".match").count() == 1
    page.locator(".tv-mode").check()
    for width in (360, 390, 768, 1920):
        page.set_viewport_size({"width": width, "height": 900})
        assert page.locator(".shell,.hero,.match").evaluate_all(
            "nodes=>nodes.every(n=>n.scrollWidth<=n.clientWidth+1)"
        ), width
    # Model a broken feed URL and a missing URL across all three score displays.
    page.route("**/badge.svg", lambda route: route.fulfill(
        content_type="image/svg+xml",
        body='<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24"/>'))
    page.evaluate("""() => {
        card.setConfig({});
        window.badges = (revision,alternates) => {
            const match = {id:"fixture",league:"eng.5",sport:"football",state:"live",
                home:{name:"Tamworth",short:"TAM",logo:"https://images.test/broken.png",
                      alternate_logos:alternates,score:0},
                away:{name:"Kidderminster",short:"KID",score:0}};
            card.hass={states:{league:{entity_id:"league",last_updated:revision,
                attributes:{sports_centre:true,competition:"eng.5",matches:[match]}}}};
        };
        badges(1,["https://images.test/badge.svg"]);
    }""")
    page.locator("[data-filter=football]").click()
    for area in (".hero-team", ".team", ".side-name"):
        page.locator(area + " img[src$='badge.svg']").wait_for(timeout=3000)
        assert page.locator(area + " .badge-text").inner_text() == "KID"
    page.evaluate("badges(2,[])")
    page.wait_for_function("""() => card.shadowRoot.querySelectorAll('.badge-text').length===6""",
                           timeout=3000)
    page.evaluate("""card.setConfig({badge_overrides:{
        Tamworth:"/local/tam/badge.svg",Kidderminster:"/local/kid/badge.svg"}})""")
    page.wait_for_function("""() => [...card.shadowRoot.querySelectorAll('img')]
        .filter(i=>i.naturalWidth===24 && i.src.includes('/local/')).length===6""", timeout=3000)
    # The same local digest must work for competition and team images.
    digest = "/sports_centre_badges/" + "a" * 64
    page.route("**" + digest, lambda route: route.fulfill(
        content_type="image/svg+xml",
        body='<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32"/>'))
    page.evaluate("""url => {
        card.setConfig({});
        const match = {id:"local",league:"eng.5",league_logo:url,sport:"football",state:"live",
          home:{name:"Tamworth",logo:url,score:0},away:{name:"Kidderminster",logo:url,score:1}};
        card.hass={states:{local:{entity_id:"local",last_updated:3,
          attributes:{sports_centre:true,competition:"eng.5",matches:[match]}}}};
    }""", digest)
    page.wait_for_function("""() => [...card.shadowRoot.querySelectorAll('img')]
        .filter(i=>i.naturalWidth===32).length===9""", timeout=3000)
    page.set_viewport_size({"width": 375, "height": 850})
    page.evaluate("""() => {
      window.indicators=(revision,running=true)=>{
        const hockey=revision>1;
        const league=hockey?"nhl":"eng.1";
        const match={id:league,league,state:"live",sport:hockey?"nhl":"football",
          home:{name:"Toronto",score:1},away:{name:"Boston",score:2}};
        if(!hockey)match.home.red_cards=2;
        else if(revision<4){
          Object.assign(match,{strength:"5v4",pp_running:running,pp_seconds:84});
          match.home.indicators=["PP"];
          match.away.indicators=["PK","EN"];
        }
        card.hass={states:{ind:{entity_id:"ind",last_updated:revision,
          attributes:{sports_centre:true,competition:league,matches:[match],updated:new Date().toISOString()}}}};
      };
      indicators(1);
    }""")
    assert page.locator(".dismissal").count() == 3
    assert page.locator(".dismissal").first.get_attribute("aria-label") == "2 red cards"
    page.locator("[data-filter=all]").click()
    page.evaluate("indicators(2)")
    for tag in ("PP", "PK", "EN"):
        assert page.locator("." + tag).count() == 3
    page.clock.fast_forward(3100)
    assert page.locator(".pp-clock").all_text_contents() == ["PP 1:21"] * 3
    page.evaluate("indicators(3,false)")
    page.clock.fast_forward(3100)
    assert page.locator(".pp-clock").all_text_contents() == ["PP 1:24"] * 3
    for section in ("scoreboard", "events", "fixtures"):
        page.locator(f'[aria-controls="{section}"]').click()
        assert not page.locator("#"+section).is_visible()
    page.evaluate("card.setConfig({}); indicators(4)")
    page.clock.fast_forward(16000)
    assert page.evaluate("card._sideIndex") == 0
    assert page.locator(".hero").is_visible()
    for section in ("scoreboard", "events", "fixtures"):
        assert not page.locator("#"+section).is_visible()
        page.locator(f'[aria-controls="{section}"]').click()
        assert page.locator("#"+section).is_visible()
    assert not page.locator(".indicator,.dismissal,.situation").count()
    page.evaluate("""() => {
      window.multi=points=>{
        const states={};
        for(const [league,sport,title,status] of [
          ["nba","basketball","Basketball","4:10 - 4th"],
          ["wnba","basketball","Basketball","Halftime"],
          ["mlb","baseball","Baseball","Top 7th"],
          ["nfl","american_football","American football","3:21 - 2nd"]]){
          const game={id:league,sport,league,state:"live",status,
            home:{name:"Home",score:points},away:{name:"Visitors",score:110}};
          states[league]={entity_id:league,last_updated:points,attributes:{
            sports_centre:true,competition:league,competition_name:league.toUpperCase(),
            sport,sport_name:title,matches:[game]}};
        }
        card.hass={states};
      };
      multi(112);
    }""")
    assert page.locator(".tab").count() == 4
    page.locator("[data-filter=basketball]").click()
    assert page.locator(".match").count() == 2
    page.locator("select").select_option("nba")
    page.evaluate("multi(115)")
    assert not banner.inner_text()
    assert "115" in hero.inner_text() and "4:10 - 4th" in hero.inner_text()
    assert page.locator(".match").count() == 1
    page.locator("[data-filter=baseball]").click()
    assert "Top 7th" in hero.inner_text()
    assert page.locator(".shell,.tabs,.hero,.match").evaluate_all(
        "nodes=>nodes.every(n=>n.scrollWidth<=n.clientWidth+1)")
    page.locator("[data-filter=american_football]").click()
    assert "3:21 - 2nd" in hero.inner_text()
    page.evaluate("""() => {
      const m={id:"cricket:1",sport:"cricket",league:"cricket",status:"Day 3",state:"live",
        home:{name:"England",score:"250/10"},away:{name:"Australia",score:"61/0"},
        innings:["Australia 300/10","England 250/10","Australia 61/0 (11.5 ov)"]};
      card.hass={states:{c:{entity_id:"c",last_updated:1,attributes:{competition:"cricket",
          sport:"cricket",sport_name:"Cricket",competition_name:"Current matches",
          sports_centre:true,matches:[m]}}}};
    }""")
    page.locator("[data-filter=cricket]").click()
    assert "250/10" in hero.inner_text()
    assert page.locator(".innings").count() == 3
    assert "11.5 ov" in page.locator(".match").inner_text()
    assert page.locator(".shell,.hero,.match").evaluate_all(
        "nodes=>nodes.every(n=>n.scrollWidth<=n.clientWidth+1)")
    # Only two competition sensors have arrived. All selected tabs must be usable.
    page.evaluate("""() => {
      window.selection=(version,keys)=>{
        const ids={"eng.1":"football",nhl:"nhl",nba:"basketball",wnba:"basketball",
                   nfl:"american_football",mlb:"baseball",cricket:"cricket",rugby:"rugby_union"};
        const selected_competitions=Object.fromEntries(keys.map(k=>[k,
          {sport:ids[k],competition_name:k.toUpperCase()}]));
        const states={};
        for(const k of ["eng.1","nhl"]){
          states[k]={entity_id:k,last_updated:version,attributes:{sports_centre:true,
            competition:k,sport:ids[k],selected_competitions,matches:[]}};
        }
        card.hass={states};
      };
      selection(21,["eng.1","nhl","nba","wnba","nfl","mlb","cricket","rugby"]);
    }""")
    assert page.locator(".tab").all_text_contents() == [
        "All sports","Football","NHL","Basketball","American football","Baseball","Cricket","Rugby union"]
    for width in (320, 390, 1280):
        page.set_viewport_size({"width": width, "height": 850})
        assert page.locator(".tabs").evaluate("el=>el.scrollWidth<=el.clientWidth")
    for sport in ("basketball","american_football","baseball","cricket","rugby_union"):
        tab = page.locator(f'[data-filter="{sport}"]')
        tab.click()
        assert tab.get_attribute("aria-pressed") == "true"
        assert "Waiting" in hero.inner_text()
        if sport == "basketball":
            assert page.locator("select option").all_text_contents() == ["All competitions","NBA","WNBA"]
    page.evaluate('selection(22,["nhl"])')
    assert page.locator(".tab").all_text_contents() == ["All sports","NHL"]
    assert page.locator(".tab.active").inner_text() == "All sports"
    assert not errors, errors
    page.evaluate("""() => {
      card.hass={states:{race:{entity_id:"race",last_updated:23,attributes:{
        sports_centre:true,competition:"api_f1",sport:"f1",sport_name:"Formula 1",
        competition_name:"Formula 1",matches:[],racing:["British GP","Qualifying"]}}}};
    }""")
    page.locator('[data-filter="f1"]').click()
    assert "Live timing unavailable" in page.locator(".racing").inner_text()
    page.locator(".live-only").uncheck()
    assert "British GP" in page.locator(".racing").inner_text()
    assert not page.locator(".sections").is_visible()
    page.locator(".shell").evaluate("el=>el.classList.add('hide-events')")
    assert page.locator(".racing article").is_visible()
    assert not page.locator(".layout").is_visible()
    page.evaluate("""() => {
      card.hass={states:{...card._hass.states, hockey:{entity_id:"hockey",last_updated:24,
        attributes:{sports_centre:true,competition:"nhl",sport:"nhl",competition_name:"NHL",matches:[]}}}};
    }""")
    for width in (375,1625):
        page.set_viewport_size({"width":width,"height":900})
        page.locator('[data-filter="all"]').click()
        assert page.locator(".layout").is_visible()
        assert not page.locator(".racing").is_visible()
        page.locator("select").select_option("api_f1")
        assert "British GP" in page.locator(".racing").inner_text()
        page.locator("select").select_option("")
        assert not page.locator(".racing").is_visible()
        page.locator('[data-filter="f1"]').click()
        assert page.locator(".racing").is_visible()
    page.evaluate('selection(24,["nhl"])')
    assert page.locator(".layout").is_visible()
    assert not errors, errors
    # A previous sensor can still carry the old selection during a reload.
    import runpy
    const = runpy.run_path(str(card.parents[1] / "const.py"))
    selected = {k: dict(sport=v, sport_name=const["SPORT_NAMES"][v],
                        competition_name=const["LEAGUES"][k]) for k,v in const["SPORTS"].items()}
    page.evaluate("""selected=>{
      const state=(key,time,selection)=>({entity_id:key,last_updated:time,state:"0",
        attributes:{sports_centre:true,competition:key,matches:[],selected_competitions:selection}});
      card.hass={states:{old:state("eng.1","2026-01-01T00:00:00Z",{"eng.1":selected["eng.1"],nhl:selected.nhl}),
                         current:state("nhl","2026-01-01T00:01:00Z",selected)}};
    }""",selected)
    assert page.locator(".tab").count() == 1+len(set(const["SPORTS"].values())), page.locator(".tab").all_text_contents()
    for width in (1640,375):
        page.set_viewport_size({"width":width,"height":850})
        assert page.locator(".tabs").evaluate("el=>el.scrollWidth<=el.clientWidth")
    assert not errors, errors
    page.evaluate("""() => {
      window.merged=(revision,goals,stale=false,extra=false,merge=true)=>{
        const states={};
        for (const [league,name] of [["eng.1","Man United"],["api_football","Manchester United"],["pro_football","Man Utd"]]){
          const keyless=league==="eng.1";
          const game={id:league,league,sport:"football",state:"live",status:"15'",start:"2026-12-26T15:00Z",
            tournament:"Premier League",country:"England",home:{name,score:keyless?goals:1,short:"MUN"},
            away:{name:keyless?"Liverpool":"Liverpool FC",short:"LIV",score:0},lines:keyless?[]:["Possession"]};
          const matches=[game];
          if(extra && league==="api_football")matches.push({...game,id:"later",start:"2026-12-26T19:00Z"},
            {...game,id:"cup",tournament:"FA Cup"},{...game,id:"other",country:"Jamaica"});
          states[league]={entity_id:league,last_updated:"2026-12-26T15:0"+revision+":00Z",
            attributes:{sports_centre:true,sport:"football",competition:league,competition_name:league,
              provider_preferences:{merge},matches,stale:keyless&&stale,events:goals?[{match_id:league,
              kind:keyless?"GOAL":"SCORE UPDATE",match:"MUN 1–0 LIV",observed:game.start}]:[]}};
        }
        card.hass={states};
      };
      merged(1,0);
    }""")
    assert page.evaluate("card._matches.length===1 && card._matches[0].home.score===0")
    assert "England" in hero.inner_text() and "Possession" in hero.inner_text()
    page.evaluate("merged(2,1)")
    assert page.evaluate("card._events.length===1 && card._events[0].kind==='GOAL'")
    assert page.evaluate("card._announced.has(JSON.stringify(['eng.1',1,0]))")
    page.locator("select").select_option("pro_football")
    assert page.evaluate("card._filtered().length===1")
    page.evaluate("merged(3,0,true)")
    assert page.evaluate("card._matches[0].home.score===1 && card._matches[0].id==='eng.1'")
    page.evaluate("merged(4,1,false,true)")
    assert page.evaluate("card._matches.length===4")
    page.evaluate("merged(5,1,false,false,false)")
    assert page.evaluate("card._matches.length===3")
    assert not errors, errors
    page.evaluate("""() => {
      const states={};
      for(const [league,home,away,country] of [
        ["nhl","Blues","Rangers",""],["api_hockey","St Louis Blues","NY Rangers","USA"],
        ["pro_hockey","St. Louis Blues","New York Rangers","North America"]]){
        const game={id:league,league,sport:"nhl",state:"live",status:league==="nhl"?"Intermission":"1st period",
          start:"2026-12-27T00:00Z",country,tournament:"NHL",home:{name:home,score:0,short:"STL"},
          away:{name:away,score:2,short:"NYR"}};
        const matches=[game];
        if(league==="pro_hockey")matches.push({...game,id:"ahl",tournament:"AHL"},
          {...game,id:"later",start:"2026-12-28T00:00Z"});
        states[league]={entity_id:league,last_updated:50,attributes:{sports_centre:true,
          sport:"nhl",competition:league,competition_name:league,matches}};
      }
      card.hass={states};
    }""")
    assert page.evaluate("card._matches.length") == 3
    assert page.evaluate("card._matches[0].leagues.length===3 && card._matches[0].status==='Intermission'")
    assert not errors, errors
    page.evaluate("""() => {
      let revision=100;
      window.pair=(sport,league,title,other,home,away,home2,away2,country="",country2="",offset=0)=>{
        const states={};
        for(const i of [0,1]){
          const key=i?"pro_"+sport:league;
          const game={id:key,league:key,sport,state:"live",status:"LIVE",tournament:i?other:title,
            country:i?country2:country,start:new Date(1800000000000+i*offset*60000).toISOString(),
            home:{name:i?home2:home,score:1,short:"AAA"},away:{name:i?away2:away,score:0,short:"BBB"}};
          const event={match_id:key,kind:"GOAL",clock:"12",team:game.home.name,player:"Player",match:"AAA 1–0 BBB"};
          states[key]={entity_id:key,last_updated:++revision,attributes:{sports_centre:true,
            competition:key,sport,competition_name:key,matches:[game],events:[event]}};
        }
        card.hass={states};
        return [card._matches.length,card._events.length];
      };
    }""")
    cases = [
        ["basketball","nba","NBA","National Basketball Association","LA Lakers","Boston Celtics","Lakers","BOS","USA","United States"],
        ["basketball","wnba","WNBA","WNBA","NY Liberty","Indiana Fever","Liberty","Fever"],
        ["baseball","mlb","MLB","Major League Baseball","New York Yankees","Boston Red Sox","NYY","Red Sox"],
        ["american_football","nfl","NFL","National Football League","Kansas City Chiefs","Philadelphia Eagles","Chiefs","PHI"],
        ["nhl","api_hockey","AHL","American Hockey League","Chicago Wolves","Grand Rapids Griffins","Wolves","Griffins"],
        ["rugby_league","rugby_league","NRL","National Rugby League","Brisbane Broncos","Melbourne Storm","Broncos","Storm"],
        ["rugby_union","rugby","URC","United Rugby Championship","Leinster RFC","Munster","Leinster","Munster"],
        ["cricket","cricket","IPL","Indian Premier League","Mumbai Indians","Chennai Super Kings","MI","CSK"],
        ["volleyball","api_volleyball","Division 1","Division 1","East City Stars","West City Stars","ECS","WCS"],
        ["football","eng.1","Premier League","EPL","Man Utd","Spurs","Manchester United","Tottenham Hotspur","England","ENG",15],
    ]
    for case in cases:
        assert page.evaluate("args=>pair(...args)",case)==[1,1], case
    # A score should only be announced once when the preferred feed goes away.
    page.evaluate("""()=>{
      pair("football","eng.1","Premier League","Premier League","Arsenal","Chelsea","Arsenal","Chelsea");
      const states=card._hass.states;
      const backup=states.pro_football;
      function update(score,version){
        const game=backup.attributes.matches[0];
        card.hass={states:{pro_football:{...backup,last_updated:version,attributes:{
          ...backup.attributes,matches:[{...game,home:{...game.home,score}}]}}}};
      }
      update(2,301);
      update(1,302);
      update(2,303);
    }""")
    assert page.evaluate("card._matches[0].id==='eng.1' && card._announced.has(JSON.stringify(['eng.1',2,0]))")
    assert not page.evaluate("card._announced.has(JSON.stringify(['pro_football',2,0]))")
    for suffix in (" U21"," Women"," II"," Reserves"," B"," Youth"):
        case=["football","eng.1","Premier League","Premier League","Arsenal","Chelsea","Arsenal"+suffix,"Chelsea"]
        assert page.evaluate("args=>pair(...args)",case)==[2,2], case
    for country,minutes in [("Jamaica",0),("England",16)]:
        assert page.evaluate("args=>pair(...args)",cases[-1][:9]+[country,minutes])==[2,2]
    assert not errors, errors
    browser.close()
    print("Card smoke checks passed")
