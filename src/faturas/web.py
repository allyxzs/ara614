"""Interface web do ARA 614: uma caixa registradora antiga com fita de papel."""

PAGINA = """<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 614 · Faturas Automáticas</title>
<style>
  *{box-sizing:border-box}
  body{margin:0;background:#2b1d12;background-image:repeating-linear-gradient(90deg,#2b1d12 0 46px,#332416 46px 48px);
    font-family:Georgia,'Times New Roman',serif;color:#f3e5c3;padding:26px 14px 44px}
  .balcao{max-width:1060px;margin:0 auto;display:flex;gap:0;align-items:flex-start}
  .registradora{flex:1;background:linear-gradient(180deg,#7a5a22,#5c4214 55%,#4a350f);
    border:6px solid #2e2008;border-radius:26px 26px 14px 14px;padding:22px 26px 26px;
    box-shadow:0 22px 44px rgba(0,0,0,.55),inset 0 2px 0 #c9a24d}
  .placa{text-align:center;letter-spacing:.28em;font-variant:small-caps;color:#f7e7bb;
    border:2px solid #c9a24d;border-radius:10px;padding:8px 4px;background:#3d2c0d}
  .placa b{font-size:26px;display:block;letter-spacing:.18em}
  .placa span{font-size:12px;color:#d9bd7a}
  .janela{margin:18px auto 6px;background:#f7f0dd;color:#3a2a18;border:5px inset #8a6d2f;
    border-radius:8px;padding:12px 16px;font-family:'Courier New',monospace;text-align:center}
  .janela .total{font-size:34px;font-weight:bold}
  .janela .detalhe{font-size:13px;color:#6b5636}
  .teclas{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;margin:20px 4px 4px}
  .tecla{background:radial-gradient(circle at 35% 30%,#fff8e6,#e8d9ae 70%);color:#4a350f;
    border:3px solid #2e2008;border-radius:50%;aspect-ratio:1;font-family:'Courier New',monospace;
    font-weight:bold;font-size:13px;cursor:pointer;box-shadow:0 4px 0 #2e2008;padding:2px}
  .tecla:active{transform:translateY(3px);box-shadow:0 1px 0 #2e2008}
  .tecla small{display:block;font-weight:normal;font-size:10px}
  .gaveta{margin-top:18px;background:#3d2c0d;border:3px solid #c9a24d;border-radius:10px;padding:14px}
  .gaveta label{font-size:13px;color:#d9bd7a;letter-spacing:.08em}
  textarea{width:100%;height:104px;margin:6px 0 10px;background:#f7f0dd;color:#3a2a18;border:none;
    border-radius:6px;padding:10px;font-family:'Courier New',monospace;font-size:12px}
  .linha{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
  input[type=date]{background:#f7f0dd;border:none;border-radius:6px;padding:8px;font-family:inherit}
  button.acao{background:#b03a2e;color:#fff8e6;border:3px solid #2e2008;border-radius:24px;
    padding:10px 22px;font-family:Georgia,serif;font-size:15px;cursor:pointer;box-shadow:0 4px 0 #2e2008}
  button.acao:active{transform:translateY(3px);box-shadow:none}
  .fita{width:308px;margin-left:-8px;margin-top:34px;background:#fdfaf0;color:#3a2a18;
    font-family:'Courier New',monospace;font-size:12.5px;line-height:1.55;padding:20px 18px 34px;
    box-shadow:6px 14px 28px rgba(0,0,0,.5);transform:rotate(1.2deg);
    clip-path:polygon(0 0,100% 0,100% 97%,94% 100%,86% 97%,78% 100%,70% 97%,62% 100%,54% 97%,46% 100%,38% 97%,30% 100%,22% 97%,14% 100%,6% 97%,0 100%)}
  .fita h2{font-size:15px;text-align:center;margin:0 0 4px;letter-spacing:.14em}
  .fita .centro{text-align:center}
  .fita hr{border:none;border-top:2px dashed #b9a678;margin:10px 0}
  .fita .item{display:flex;justify-content:space-between;gap:8px}
  .vencida{color:#b03a2e;font-weight:bold}.paga{color:#2e7d4f}
  .rodape{max-width:1060px;margin:18px auto 0;text-align:center;color:#cbb27a;font-size:13px}
  @media(max-width:820px){.balcao{flex-direction:column}.fita{width:100%;margin:18px 0 0}}
</style></head><body>
<div class="balcao">
  <section class="registradora" aria-label="Caixa registradora de faturas">
    <div class="placa"><b>Faturas Automáticas</b><span>ARA 614 · cobrança · lembrete · conciliação</span></div>
    <div class="janela"><div class="detalhe" id="janela-ref">fita de demonstração local</div>
      <div class="total" id="janela-total">—</div>
      <div class="detalhe" id="janela-detalhe">aperte uma tecla ou analise seu CSV</div></div>
    <div class="teclas" id="teclas"></div>
    <div class="gaveta">
      <label for="csv">CSV de faturas (fatura,cliente,emissao,vencimento,valor_centavos,status,pagamento,email,cartao_final)</label>
      <textarea id="csv" spellcheck="false"></textarea>
      <div class="linha">
        <label for="ref">Referência</label><input type="date" id="ref" value="2026-12-15">
        <button class="acao" id="analisar">Registrar na fita</button>
        <button class="acao" id="demo" style="background:#2e7d4f">Fita de exemplo</button>
      </div>
      <p style="font-size:12.5px;color:#d9bd7a;margin:10px 0 0">Tudo roda em 127.0.0.1:6140, sem nuvem.
      E-mails e cartões aparecem mascarados. Envio real só pela CLI, com URL indicada por você.</p>
    </div>
  </section>
  <aside class="fita" id="fita" aria-live="polite"><h2>*** FITA ***</h2>
    <p class="centro">carregando a demonstração…</p></aside>
</div>
<p class="rodape">Simulação local rotulada: nenhum lembrete é enviado por esta página.</p>
<script>
const $=id=>document.getElementById(id);
const reais=c=>(c<0?'-':'')+'R$ '+Math.floor(Math.abs(c)/100).toLocaleString('pt-BR')+','+String(Math.abs(c)%100).padStart(2,'0');
let dados=null;
function desenhar(d){
  dados=d;
  $('janela-total').textContent=reais(d.em_aberto_atualizado_centavos);
  $('janela-ref').textContent='em aberto atualizado · referência '+d.referencia;
  $('janela-detalhe').textContent=d.vencidas+' vencida(s) · encargos '+reais(d.encargos_centavos)+
    ' · conciliação '+d.conciliacao.taxa_conciliacao_pct+'%';
  const teclas=[['TOTAL',d.total_centavos],['RECEBIDO',d.recebido_centavos],['ABERTO',d.em_aberto_centavos],
    ['VENCIDAS',d.vencidas_centavos],['ENCARGOS',d.encargos_centavos]];
  $('teclas').innerHTML=teclas.map(([r,v])=>`<button class="tecla" data-v="${v}" data-r="${r}">${r}<small>${reais(v)}</small></button>`).join('');
  document.querySelectorAll('.tecla').forEach(t=>t.onclick=()=>{
    $('janela-total').textContent=reais(+t.dataset.v);
    $('janela-ref').textContent=t.dataset.r.toLowerCase()+' · referência '+d.referencia;});
  const linhas=d.faturas.map(f=>`<div class="item"><span class="${f.situacao==='vencida'?'vencida':f.situacao==='paga'?'paga':''}">${f.fatura} ${f.cliente}</span><span>${reais(f.valor_atualizado_centavos)}</span></div>
    <div class="item"><span>&nbsp;&nbsp;venc. ${f.vencimento} · ${f.situacao.replace('_',' ')}${f.dias_atraso?' · '+f.dias_atraso+'d':''}</span><span>${f.email_mascarado}</span></div>`).join('');
  const conc=d.conciliacao.itens.map(i=>`<div class="item"><span>${i.pagamento} → ${i.fatura} ${i.resultado}</span><span>${reais(i.valor_centavos)}</span></div>`).join('');
  $('fita').innerHTML=`<h2>*** FITA · ARA 614 ***</h2><p class="centro">referência ${d.referencia}<br>simulação local — sem envio real</p><hr>${linhas}<hr>
    <div class="item"><b>EM ABERTO ATUALIZADO</b><b>${reais(d.em_aberto_atualizado_centavos)}</b></div>
    <div class="item"><span>lembretes devidos</span><span>${d.lembretes_devidos}</span></div>
    <div class="item"><span>próximo lembrete</span><span>${d.proximo_lembrete?d.proximo_lembrete.data+' '+d.proximo_lembrete.fatura:'—'}</span></div><hr>
    <p class="centro">CONCILIAÇÃO ${d.conciliacao.taxa_conciliacao_pct}%</p>${conc}<hr><p class="centro">obrigado · volte sempre</p>`;
}
async function demo(){const r=await fetch('/api/demo');desenhar(await r.json());}
$('demo').onclick=demo;
$('analisar').onclick=async()=>{
  const r=await fetch('/api/analisar',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({faturas_csv:$('csv').value,pagamentos_csv:'',referencia:$('ref').value})});
  const d=await r.json();
  if(!r.ok){$('fita').innerHTML='<h2>*** ERRO ***</h2><p>'+d.erro+'</p>';return;}
  desenhar(d);};
fetch('/api/demo').then(r=>r.json()).then(d=>{desenhar(d);
  $('csv').value='fatura,cliente,emissao,vencimento,valor_centavos,status,pagamento,email,cartao_final\\n'+
   d.faturas.map(f=>[f.fatura,f.cliente,f.emissao,f.vencimento,f.valor_centavos,f.status,'',f.email_mascarado,''].join(',')).join('\\n');});
</script></body></html>
"""
