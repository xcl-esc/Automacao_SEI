import time
import os
import logging
import pandas as pd
import re

from num2words import num2words
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.select import Select
from log_config import setup_logging

from SEI_Geral2 import PaginaMovimentacoes


class ConsultaHistoricoSEI:
    def __init__(self, driver, unidade, grupo):
        self.driver = driver
        self.unidade = unidade
        self.grupo = grupo


    def buscar_data_recebimento(self):
        try:
            logging.info(f'Iniciando consulta de histórico para unidade: {self.unidade}')
            time.sleep(3)

            espera = WebDriverWait(self.driver, 15)
            resultados = []
            todos_processos = []
            tentativas_sem_processos = 0

            while True:
                espera.until(EC.presence_of_element_located((By.ID, "divRecebidosAreaTabela")))
                processos = self.driver.find_elements(By.CSS_SELECTOR, "#divRecebidosAreaTabela a.processoVisualizado")
                logging.info(f"Processando {len(processos)} processos nesta página")

                if len(processos) == 0:
                    tentativas_sem_processos += 1
                    logging.warning(f"Nenhum processo encontrado nesta página. Tentativas consecutivas: {tentativas_sem_processos}")
                    if tentativas_sem_processos >= 3:
                        logging.warning("3 tentativas seguidas sem processos. Encerrando execução.")
                        break
                else:
                    tentativas_sem_processos = 0

                for idx, processo in enumerate(processos):
                    try:
                        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", processo)
                        time.sleep(0.3)

                        numero_processo = processo.text.strip()
                        logging.info(f'Processando {idx+1}/{len(processos)}: {numero_processo}')

                        processo.send_keys(Keys.CONTROL + Keys.RETURN)
                        self.driver.switch_to.window(self.driver.window_handles[1])

                        PaginaMovimentacoes(self.driver, numero_processo).acessar_movimentacoes()

                        WebDriverWait(self.driver, 15).until(
                            EC.presence_of_element_located((By.CSS_SELECTOR, "#divInfraBarraLocalizacao")))

                        barra_localizacao = self.driver.find_element(By.ID, "divInfraBarraLocalizacao").text
                        match = re.search(r"Histórico do Processo\s+([\d\.\/\-]+)", barra_localizacao)
                        numero_processo_formatado = match.group(1) if match else numero_processo

                        WebDriverWait(self.driver, 15).until(
                            EC.presence_of_element_located((By.CSS_SELECTOR, "form#frmProcedimentoHistorico tr.andamentoConcluido")))

                        linhas = self.driver.find_elements(By.CSS_SELECTOR, "form#frmProcedimentoHistorico tr.andamentoConcluido")

                        data_encontrada = None
                        data_backup = None

                        for linha in reversed(linhas):
                            colunas = linha.find_elements(By.TAG_NAME, "td")
                            if len(colunas) >= 4:
                                try:
                                    unidade_historico = colunas[1].find_element(By.TAG_NAME, "a").text.strip()
                                except:
                                    unidade_historico = colunas[1].text.strip()

                                descricao = colunas[3].text.strip()
                                unidade_upper = unidade_historico.upper()

                                # PRIORIDADE 1: Unidade exata + "recebido"
                                if unidade_historico == self.unidade and "Processo recebido na unidade" in descricao:
                                    data_encontrada = colunas[0].text.strip()
                                    logging.info(f"[PRIORIDADE 1] {numero_processo_formatado} - {data_encontrada}")
                                    break

                                # PRIORIDADE 2: CGPAG + ANIST* + "recebido"
                                elif (
                                    "CGPAG" in unidade_upper and
                                    ("ANIST" in unidade_upper or "ANISTIA" in unidade_upper) and
                                    "Processo recebido na unidade" in descricao
                                ):
                                    if not data_backup:
                                        data_backup = colunas[0].text.strip()
                                        logging.info(f"[PRIORIDADE 2 - BACKUP] {numero_processo_formatado} - Unidade: {unidade_historico} - {data_backup}")

                                # PRIORIDADE 3: CGPAG + ANIST* mesmo sem "recebido"
                                elif (
                                    not data_backup and
                                    "CGPAG" in unidade_upper and
                                    ("ANIST" in unidade_upper or "ANISTIA" in unidade_upper)
                                ):
                                    data_backup = colunas[0].text.strip()
                                    logging.info(f"[PRIORIDADE 3 - Fallback] {numero_processo_formatado} - Unidade: {unidade_historico} - {data_backup}")

                                else:
                                    logging.info(f"[IGNORADO] {numero_processo_formatado} - Unidade capturada: '{unidade_historico}'")

                        if not data_encontrada and data_backup:
                            data_encontrada = data_backup
                            logging.info(f"[USANDO BACKUP] {numero_processo_formatado} - Data: {data_encontrada}")

                        todos_processos.append({
                            "Processo": numero_processo_formatado,
                            "Data": data_encontrada if data_encontrada else "NÃO ENCONTRADO"
                        })

                        if data_encontrada:
                            resultados.append({
                                "Processo": numero_processo_formatado,
                                "Data": data_encontrada
                            })

                        self.driver.close()
                        self.driver.switch_to.window(self.driver.window_handles[0])
                        time.sleep(0.5)

                    except Exception as e:
                        logging.error(f'Erro no processo {numero_processo}: {str(e)}')
                        if len(self.driver.window_handles) > 1:
                            self.driver.close()
                            self.driver.switch_to.window(self.driver.window_handles[0])
                        continue

                try:
                    botao_proxima = WebDriverWait(self.driver, 5).until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, "#lnkRecebidosProximaPaginaSuperior"))
                    )
                    botao_proxima.click()
                    time.sleep(3)
                except TimeoutException:
                    logging.info("Não há mais páginas. Processamento concluído!")
                    break

            if resultados or todos_processos:
                nome_pasta = self.unidade.split("CGPAG-")[-1]
                nome_pasta = f"CGPAG-{nome_pasta}"
                pasta = os.path.join("Historico", nome_pasta)
                os.makedirs(pasta, exist_ok=True)

                if resultados:
                    caminho_arquivo = os.path.join(pasta, "processos_recebidos.csv")
                    pd.DataFrame(resultados).to_csv(caminho_arquivo, mode="a", index=False, header=not os.path.exists(caminho_arquivo))

                caminho_todos = os.path.join(pasta, "todos_os_processos_verificados.csv")
                pd.DataFrame(todos_processos).to_csv(caminho_todos, index=False)

            return True

        except Exception as e:
            logging.error(f'Erro fatal: {str(e)}')
            return False