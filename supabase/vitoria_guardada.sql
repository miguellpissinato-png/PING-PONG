-- Vitória guardada no aparelho (aplicado no banco em 15/12/2026).
--
-- Quando o placar online cai, o site guarda o jogo rápido no próprio celular e envia depois,
-- quando a conexão volta. Esta função recebe essas vitórias atrasadas:
--   * grava com o horário em que a partida foi jogada (p_quando), para contar no dia, semana e mês certos;
--   * aceita no máximo 7 dias de atraso e nunca um horário no futuro;
--   * é segura para reenviar: a mesma chave (p_chave) nunca grava duas vezes, só devolve o id que já existe.
--     Isso cobre o caso em que o banco gravou mas a resposta não chegou ao celular.
-- Não checa a partida ao vivo nem o "toque repetido" do registrar_jogo_rapido: a vitória já aconteceu.

create or replace function public.registrar_jogo_rapido_atrasado(
  p_jogador_a bigint, p_jogador_b bigint, p_vencedor smallint, p_chave text, p_quando timestamptz)
returns bigint language plpgsql security definer set search_path to '' as $$
declare
  v_id bigint;
  v_hash text;
  v_quando timestamptz;
begin
  if p_chave is null or char_length(p_chave) < 20 then
    raise exception 'chave_invalida';
  end if;
  v_hash := encode(extensions.digest(p_chave, 'sha256'), 'hex');
  -- reenvio da mesma vitória: devolve a que já foi gravada
  select partida_id into v_id from public.partidas_rapido_chave where chave_hash = v_hash;
  if v_id is not null then
    return v_id;
  end if;
  if p_vencedor is null or p_vencedor not in (1, 2) then
    raise exception 'vencedor_invalido';
  end if;
  if p_jogador_a is null or p_jogador_b is null or p_jogador_a = p_jogador_b
     or (select count(*) from public.jogadores where id in (p_jogador_a, p_jogador_b)) <> 2 then
    raise exception 'jogador_invalido';
  end if;
  v_quando := least(now(), greatest(coalesce(p_quando, now()), now() - interval '7 days'));
  insert into public.partidas (jogador_a, jogador_b, jogos_a, jogos_b, pontos_a, pontos_b,
                               regra_pontos, regra_vantagem, regra_direto, regra_jogos, rapido, criado_em)
    values (p_jogador_a, p_jogador_b,
            case when p_vencedor = 1 then 1 else 0 end, case when p_vencedor = 2 then 1 else 0 end,
            0, 0, 1, false, null, 1, true, v_quando)
    returning id into v_id;
  insert into public.partidas_rapido_chave (partida_id, chave_hash, criada_em)
    values (v_id, v_hash, now());
  return v_id;
end;
$$;
revoke all on function public.registrar_jogo_rapido_atrasado(bigint, bigint, smallint, text, timestamptz) from public;
grant execute on function public.registrar_jogo_rapido_atrasado(bigint, bigint, smallint, text, timestamptz) to anon, authenticated;

-- As chaves ficam 8 dias (antes, 1 dia), para o reenvio de uma vitória guardada nunca gravar duas vezes.
create or replace function public.registrar_jogo_rapido(
  p_jogador_a bigint, p_jogador_b bigint, p_vencedor smallint, p_chave text)
returns bigint language plpgsql security definer set search_path to '' as $$
declare
  v_id bigint;
begin
  if p_chave is null or char_length(p_chave) < 20 then
    raise exception 'chave_invalida';
  end if;
  if p_vencedor is null or p_vencedor not in (1, 2) then
    raise exception 'vencedor_invalido';
  end if;
  if p_jogador_a is null or p_jogador_b is null or p_jogador_a = p_jogador_b
     or (select count(*) from public.jogadores where id in (p_jogador_a, p_jogador_b) and ativo) <> 2 then
    raise exception 'jogador_invalido';
  end if;
  if exists (select 1 from public.partida_ao_vivo
              where id = 1 and ativa and atualizada_em >= now() - interval '20 minutes'
                and (jogador_a in (p_jogador_a, p_jogador_b) or jogador_b in (p_jogador_a, p_jogador_b))) then
    raise exception 'em_partida';
  end if;
  if exists (select 1 from public.partidas
              where rapido and criado_em > now() - interval '15 seconds'
                and least(jogador_a, jogador_b) = least(p_jogador_a, p_jogador_b)
                and greatest(jogador_a, jogador_b) = greatest(p_jogador_a, p_jogador_b)) then
    raise exception 'repetida';
  end if;
  insert into public.partidas (jogador_a, jogador_b, jogos_a, jogos_b, pontos_a, pontos_b,
                               regra_pontos, regra_vantagem, regra_direto, regra_jogos, rapido)
    values (p_jogador_a, p_jogador_b,
            case when p_vencedor = 1 then 1 else 0 end, case when p_vencedor = 2 then 1 else 0 end,
            0, 0, 1, false, null, 1, true)
    returning id into v_id;
  insert into public.partidas_rapido_chave (partida_id, chave_hash)
    values (v_id, encode(extensions.digest(p_chave, 'sha256'), 'hex'));
  delete from public.partidas_rapido_chave where criada_em < now() - interval '8 days';
  return v_id;
end;
$$;

notify pgrst, 'reload schema';
