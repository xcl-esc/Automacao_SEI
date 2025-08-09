from passivoteste import AutomacaoPassivo
from consulta_historico import ConsultaHistoricoSEI
from tecnicos import EstatisticaTecnicos
import time
import logging
import os
from dotenv import load_dotenv

load_dotenv(override=True)

def main():
    USUARIO = os.getenv('EMAIL')
    SENHA = os.getenv('SENHAEMAIL')
    UNIDADE = 'MGI-SGP-DECIPEX-CGPAG-ANIST'

    GRUPO = UNIDADE.split("CGPAG-")[-1] if "CGPAG-" in UNIDADE else "OUTRO"
    automacao = AutomacaoPassivo(USUARIO, SENHA, UNIDADE)

    if not automacao._inicializar_navegador():
        print("Erro ao iniciar o navegador.")
        return

    if not automacao._realizar_login():
        print("Erro no login.")
        return

    automacao._fechar_tela_aviso()

    if not automacao._selecionar_unidade_mgi():
        print("Erro na seleção da unidade.")
        return
    
    tecnicos = EstatisticaTecnicos(automacao.driver, UNIDADE)
    tecnicos.extrair()

    # consulta = ConsultaHistoricoSEI(automacao.driver, UNIDADE, GRUPO)
    # consulta.buscar_data_recebimento()

    try:
        if automacao.driver:
            time.sleep(3)
            automacao.driver.quit()
            logging.info("Navegador fechado com sucesso.")
    except Exception as e:
        logging.error(f"Erro ao fechar navegador: {e}")

if __name__ == "__main__":
    main()