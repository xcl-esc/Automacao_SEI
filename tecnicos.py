import time
import logging
import sqlite3
from datetime import datetime, timedelta
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.select import Select
from log_config import setup_logging

# from SEI_Geral2 import PaginaMovimentacoes, VisualizacaoDetalhada


class EstatisticaTecnicos:
    DESCRICOES_DESCARTAR = [
        "Processo recebido na unidade",
        "Processo remetido pela unidade",
        "Processo atribuído para",
        "Cancelamento de assinatura do documento"
    ]
    
    def __init__(self, driver, unidade, db_path="estatisticas_unidade.db"):
        self.driver = driver
        self.unidade = unidade
        self.db_path = db_path
        self._criar_tabela()

    def _criar_tabela(self):
    
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS producao (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                data_hora TEXT,
                unidade TEXT,
                usuario_email TEXT,
                descricao TEXT,
                processo TEXT
            )
        """)
        conn.commit()
        conn.close()

    def _salvar_no_banco(self, registros):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.executemany("""INSERT INTO producao (data_hora, unidade, usuario_email, descricao, processo)
            VALUES (?, ?, ?, ?, ?)
        """, registros)
        conn.commit()
        conn.close()

    def extrair(self, data_referencia=None):
        
        if not data_referencia:
            data_referencia = (datetime.today() - timedelta(days=1)).strftime("%d/%m/%Y") #o que sao essas porcentagens?
        
        logging.info(f"Iniciando extração para data: {data_referencia}")

        WebDriverWait(self.driver, 15).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, '#infraMenu > li:nth-child(8) > a > span'))
        ).click()
        
        WebDriverWait(self.driver, 20).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, 'a[link="gerar_estatisticas_unidade"]'))
        ).click()
        
        campo_inicio =  WebDriverWait(self.driver, 10).until(
            EC.element_to_be_clickable((By.ID, 'txtPeriodoDe'))
        )
        campo_inicio.clear()
        campo_inicio.send_keys(data_referencia)

        campo_final = WebDriverWait(self.driver, 10).until(
            EC.element_to_be_clickable((By.ID, 'txtPeriodoA'))
        )
        campo_final.clear()
        campo_final.send_keys(data_referencia)
        time.sleep(15)

       
       
        # tabela = WebDriverWait(self.driver, 15).until(
        #     EC.presence_of_element_located((By.CSS_SELECTOR, "table"))
        # )

        # linhas = tabela.find_elements(By.CSS_SELECTOR, "tbody tr")
        # logging.info(f"{len(linhas)} linhas encontradas na tabela.")

        # registros_por_tecnico = []

        # for linha in linhas:
        #     colunas = [col.text.strip() for col in linha.find_elements(By.TAG_NAME, "td")]
        #     if len(colunas) < 4:
        #         continue

        #     data_hora, unidade, usuario_email, descricao = colunas[:4]
        #     processo = colunas[4] if len(colunas) > 4 else None

        #     if not data_hora.startswith(data_referencia):
        #         continue

        #     if any(ignorar in descricao for ignorar in self.DESCRICOES_DESCARTAR):
        #         continue

        #     registros_por_tecnico.append((
        #         data_hora, unidade, usuario_email, descricao, processo
        #     ))

        
        # if registros_por_tecnico:
        #     self._salvar_no_banco(registros_por_tecnico)
        #     logging.info(f"{len(registros_por_tecnico)} registros salvos no banco {self.db_path}")
        # else:
        #     logging.info("Nenhum registro válido encontrado para salvar.")