// Verificador documental, sem dependências. Node >= 18: node GOVERNANCE/validate_context.cjs [--self-test] (raiz do projeto)
// Executar a partir de qualquer diretório. Não executa ciência nem certifica compreensão.
function validate(snapshot) {
  const {files, paths, blobs} = snapshot;
  const errors = [], warnings = [];
  const check = (ok, msg) => { if (!ok) errors.push(msg); };
  const state = files["GOVERNANCE/PROJECT_STATE.md"] || "";
  const agents = files["AGENTS.md"] || "";
  const start = "## CURSOR CANÔNICO — leitura inicial obrigatória";
  const end = "## FIM DO CURSOR CANÔNICO";
  check(state.split(start).length === 2 && state.split(end).length === 2 && state.indexOf(start) < state.indexOf(end), "delimitadores do cursor");
  const cursor = state.split(start)[1]?.split(end)[0] || "";
  const unit = cursor.match(/Única unidade operacional: ([\w.-]+) (?:PENDENTE|EM EXECUÇÃO)/);
  const scientific = cursor.match(/^- (SC-[\w.]+) PENDENTE,/m);
  const active = unit || scientific;
  check(!!active, "unidade ativa/pendente ausente");
  const tickets = state.match(/^- TCC ativo \|.*$/gm) || [];
  check(tickets.length === 1 && cursor.includes(tickets[0]), "TCC único dentro do cursor");
  const ticket = tickets[0] || "";
  const m = ticket.match(/^- TCC ativo \| ([\w.-]+) \| (N[123])\b/);
  check(!!m && m[1] === active?.[1], "TCC incompatível com unidade");
  for (const label of ["origem", "Fontes obrigatórias:", "Revisão retrospectiva:", "Aceite:"]) check(ticket.includes(label), "TCC sem "+label);
  const sources = ticket.split("Fontes obrigatórias:")[1]?.split("Revisão retrospectiva:")[0] || "";
  const refs = [...sources.matchAll(/(?:[\w-]+\/)*[\w-]+\.md\b/g)].map(x=>x[0]);
  check(refs.length > 0, "TCC sem localizador documental verificável");
  for (const ref of refs) check(paths.includes(ref), "fonte TCC inexistente: "+ref);
  check(agents.includes("Continuidade contextual") && agents.includes("N1") && agents.includes("N2") && agents.includes("N3"), "governança contextual ausente");
  const archive = "GOVERNANCE/CHECKPOINTS/LEGACY_CP000_CP038.md";
  check(blobs[archive] === "085e286e308306f0c2e19840dd79e22cca4a82a4", "blob histórico divergente");
  const lines = (files[archive] || "").split("\n");
  const idx = files["GOVERNANCE/CHECKPOINTS/INDEX.md"] || "";
  const ids = new Set();
  for (const row of idx.matchAll(/^\| ((?:CP-|HC-).*?) \| (\d+)–(\d+) \|$/gm)) {
    const id = row[1].split(" —")[0];
    check(!ids.has(row[1]), "registro histórico duplicado: "+row[1]); ids.add(row[1]);
    const lo=+row[2], hi=+row[3];
    check(lo>=1 && hi>=lo && hi<=lines.length && lines[lo-1] === "### "+row[1], "intervalo histórico inválido: "+id);
  }
  check(ids.size>0, "índice histórico vazio");
  for (const [name, body] of Object.entries(files)) {
    if (name===archive) continue; // arquivo imutável: links históricos não são ativos
    for (const match of body.matchAll(/\]\(([^)]+)\)/g)) {
      const target=match[1].split("#")[0];
      if (!target || /^[a-z]+:/i.test(target)) continue;
      const parts=name.split("/").slice(0,-1);
      for (const p of target.split("/")) { if(p==="..") parts.pop(); else if(p && p!==".") parts.push(p); }
      const resolved=parts.join("/");
      check(paths.includes(resolved), "link local inválido: "+name+" -> "+target);
    }
  }
  for (const p of ["README.md","GOVERNANCE/PROJECT_STATE.md","AGENTS.md","GOVERNANCE/SCIENTIFIC_CONTEXT.md","GOVERNANCE/PROJECT_INDEX.md","GOVERNANCE/CHECKPOINTS/INDEX.md"]) check(typeof files[p]==="string","documento ausente: "+p);
  const entry=files["AGENTS.md"]||"";
  check(entry.includes("](GOVERNANCE/PROJECT_STATE.md)"), "localizador de entrada inválido: PROJECT_STATE.md");
  check(!paths.includes("GOVERNANCE/AGENTS.md") && !Object.hasOwn(files,"GOVERNANCE/AGENTS.md"), "protocolo redundante em GOVERNANCE");
  check(!entry.includes(start) && !entry.includes(end) && !/^- TCC ativo \|/m.test(entry), "estado duplicado na raiz");
  check(!paths.includes("PROJECT_STATE.md") && !Object.hasOwn(files,"PROJECT_STATE.md"), "estado redundante na raiz");
  check((Object.values(files).filter((body)=>body.includes(start)).length - Number((files[archive]||"").includes(start)))===1,"cursor canônico duplicado");
  const bytes = Object.fromEntries(["AGENTS.md","GOVERNANCE/PROJECT_STATE.md","GOVERNANCE/SCIENTIFIC_CONTEXT.md","GOVERNANCE/PROJECT_INDEX.md"].map(p=>[p, new TextEncoder().encode(files[p]||"").length]));
  if (bytes["GOVERNANCE/PROJECT_STATE.md"]>6000) warnings.push("revisar crescimento do estado; bytes não são tokens");
  if (bytes["AGENTS.md"]>9000) warnings.push("revisar crescimento da governança; bytes não são tokens");
  return {errors,warnings,bytes};
}
function selfTest(snapshot) {
  const cases = [
    ["positivo", ()=>{}, null],
    ["ticket ausente", s=>{s.files["GOVERNANCE/PROJECT_STATE.md"]=s.files["GOVERNANCE/PROJECT_STATE.md"].replace(/^- TCC ativo \|.*\n/m,"");}, "TCC único"],
    ["ticket duplicado", s=>{const v=s.files["GOVERNANCE/PROJECT_STATE.md"];s.files["GOVERNANCE/PROJECT_STATE.md"]=v.replace("## FIM DO CURSOR CANÔNICO",v.match(/^- TCC ativo \|.*$/m)[0]+"\n## FIM DO CURSOR CANÔNICO");}, "TCC único"],
    ["ticket divergente", s=>{s.files["GOVERNANCE/PROJECT_STATE.md"]=s.files["GOVERNANCE/PROJECT_STATE.md"].replace(/TCC ativo \| [\w.-]+/,"TCC ativo | INVALIDO");}, "TCC incompatível"],
    ["fonte ausente", s=>{s.files["GOVERNANCE/PROJECT_STATE.md"]=s.files["GOVERNANCE/PROJECT_STATE.md"].replace("Fontes obrigatórias:","Fontes obrigatórias: INEXISTENTE.md,");}, "fonte TCC inexistente"],
    ["link inválido", s=>{s.files["GOVERNANCE/PROJECT_INDEX.md"]+="\n[x](INEXISTENTE.md)";}, "link local inválido"],
    ["blob divergente", s=>{s.blobs["GOVERNANCE/CHECKPOINTS/LEGACY_CP000_CP038.md"]="invalid";}, "blob histórico divergente"],
    ["localizador inválido", s=>{s.files["AGENTS.md"]="sem destino";}, "localizador de entrada inválido"],
    ["cursor duplicado na raiz", s=>{s.files["AGENTS.md"]+="\n## CURSOR CANÔNICO — leitura inicial obrigatória";}, "estado duplicado na raiz"],
    ["estado redundante na raiz", s=>{s.files["PROJECT_STATE.md"]="localizador";s.paths.push("PROJECT_STATE.md");}, "estado redundante na raiz"],
    ["protocolo redundante", s=>{s.files["GOVERNANCE/AGENTS.md"]=s.files["AGENTS.md"];s.paths.push("GOVERNANCE/AGENTS.md");}, "protocolo redundante em GOVERNANCE"],
    ["intervalo inválido", s=>{s.files["GOVERNANCE/CHECKPOINTS/INDEX.md"]=s.files["GOVERNANCE/CHECKPOINTS/INDEX.md"].replace(/\| 88–138 \|/,"| 89–138 |");}, "intervalo histórico inválido"],
  ];
  return cases.map(([name,mutate,expected])=>{const copy=JSON.parse(JSON.stringify(snapshot));mutate(copy);const result=validate(copy);return {name,passed:expected?result.errors.some(e=>e.includes(expected)):result.errors.length===0,errors:result.errors};});
}
if (typeof module !== "undefined") module.exports={validate,selfTest};
if (typeof require !== "undefined" && require.main === module) {
  const fs=require("node:fs"), path=require("node:path"), cp=require("node:child_process");
  const root=path.resolve(__dirname, "..");
  const git=(...args)=>cp.execFileSync("git",["-C",root,...args],{encoding:"utf8"}).trim();
  const paths=git("ls-files").split("\n").filter(Boolean);
  // ls-files is relative to cwd; add directories for link validation.
  const all=new Set(paths);
  for(const p of paths){const a=p.split("/");while(a.length>1){a.pop();all.add(a.join("/"));}}
  const files={},blobs={};
  for(const p of paths.filter(p=>p.endsWith(".md")&&!p.startsWith("statistical_candles/"))){files[p]=fs.readFileSync(path.join(root,p),"utf8");blobs[p]=git("hash-object",p);}
  const snapshot={files,paths:[...all],blobs};
  const result=process.argv.includes("--self-test")?selfTest(snapshot):validate(snapshot);
  console.log(JSON.stringify(result,null,2));
  process.exitCode=Array.isArray(result)?Number(result.some(x=>!x.passed)):Number(result.errors.length>0);
}
