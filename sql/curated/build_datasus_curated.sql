-- Camada curada agregada do DATASUS no BigQuery (`datasus_curated`).
-- Tabelas mensais particionadas por `competencia` e clusterizadas por `uf` e `id_municipio_ibge`
-- para manter custo controlado (`maximum_bytes_billed`) e baixa latencia no servidor MCP.

-- 1. CNES: Rede Assistencial (estabelecimentos, leitos SUS/nao-SUS, equipamentos)
CREATE OR REPLACE TABLE `${PROJECT_ID}.datasus_curated.cnes_rede_mensal`
PARTITION BY competencia
CLUSTER BY uf, id_municipio_ibge, tipo_unidade AS
SELECT
  DATE(ano, mes, 1) AS competencia,
  sigla_uf AS uf,
  CAST(id_municipio AS STRING) AS id_municipio_ibge,
  COALESCE(tipo_unidade, 'OUTROS') AS tipo_unidade,
  COUNT(DISTINCT id_estabelecimento_cnes) AS total_estabelecimentos,
  SUM(COALESCE(quantidade_leitos_existentes, 0)) AS leitos_existentes,
  SUM(COALESCE(quantidade_leitos_sus, 0)) AS leitos_sus,
  SUM(COALESCE(quantidade_leitos_uti_sus, 0)) AS leitos_uti_sus
FROM `basedosdados.br_ms_cnes.estabelecimento`
WHERE ano >= EXTRACT(YEAR FROM DATE_SUB(CURRENT_DATE(), INTERVAL 3 YEAR))
GROUP BY 1, 2, 3, 4;

-- 2. SIH: Internacoes Hospitalares agregadas por capitulo CID-10
CREATE OR REPLACE TABLE `${PROJECT_ID}.datasus_curated.sih_internacoes_mensal`
PARTITION BY competencia
CLUSTER BY uf, id_municipio_ibge, capitulo_cid10 AS
SELECT
  DATE(ano, mes, 1) AS competencia,
  sigla_uf AS uf,
  CAST(id_municipio AS STRING) AS id_municipio_ibge,
  SUBSTR(COALESCE(diagnostico_principal, 'Z00'), 1, 1) AS capitulo_cid10,
  COUNT(*) AS total_internacoes,
  SUM(CASE WHEN indicador_obito = 1 THEN 1 ELSE 0 END) AS obitos_hospitalares,
  ROUND(AVG(COALESCE(dias_permanencia, 0)), 2) AS media_permanencia_dias,
  ROUND(AVG(COALESCE(valor_total, 0)), 2) AS valor_medio_aih_brl
FROM `basedosdados.br_ms_sih.aihs_reduzidas`
WHERE ano >= EXTRACT(YEAR FROM DATE_SUB(CURRENT_DATE(), INTERVAL 3 YEAR))
GROUP BY 1, 2, 3, 4;

-- 3. SIA: Producao Ambulatorial agregada por grupo SIGTAP
CREATE OR REPLACE TABLE `${PROJECT_ID}.datasus_curated.sia_producao_mensal`
PARTITION BY competencia
CLUSTER BY uf, id_municipio_ibge, grupo_procedimento AS
SELECT
  DATE(ano, mes, 1) AS competencia,
  sigla_uf AS uf,
  CAST(id_municipio AS STRING) AS id_municipio_ibge,
  SUBSTR(COALESCE(procedimento, '00'), 1, 2) AS grupo_procedimento,
  SUM(COALESCE(quantidade_aprovada, 0)) AS quantidade_aprovada,
  ROUND(SUM(COALESCE(valor_aprovado, 0)), 2) AS valor_aprovado_brl
FROM `basedosdados.br_ms_sia.producao_ambulatorial`
WHERE ano >= EXTRACT(YEAR FROM DATE_SUB(CURRENT_DATE(), INTERVAL 3 YEAR))
GROUP BY 1, 2, 3, 4;

-- 4. SIM: Mortalidade agregada por capitulo CID-10, faixa etaria e sexo
CREATE OR REPLACE TABLE `${PROJECT_ID}.datasus_curated.sim_mortalidade_mensal`
PARTITION BY competencia
CLUSTER BY uf, id_municipio_ibge, capitulo_cid10 AS
SELECT
  DATE(ano, COALESCE(mes, 1), 1) AS competencia,
  sigla_uf AS uf,
  CAST(id_municipio_residencia AS STRING) AS id_municipio_ibge,
  SUBSTR(COALESCE(causa_basica, 'R99'), 1, 1) AS capitulo_cid10,
  COALESCE(sexo, 'IGNORADO') AS sexo,
  COUNT(*) AS total_obitos
FROM `basedosdados.br_ms_sim.microdados`
WHERE ano >= EXTRACT(YEAR FROM DATE_SUB(CURRENT_DATE(), INTERVAL 4 YEAR))
GROUP BY 1, 2, 3, 4, 5;
