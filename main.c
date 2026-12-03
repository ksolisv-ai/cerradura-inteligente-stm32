#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(address))

/* Registros del Sistema (RCC) y memoria */
#define RCC_BASE      (0x40021000UL)
#define RCC_CR        REG32(RCC_BASE + 0x00UL)
#define RCC_CFGR      REG32(RCC_BASE + 0x08UL)
#define RCC_AHB2ENR   REG32(RCC_BASE + 0x4CUL)
#define RCC_APB1ENR1  REG32(RCC_BASE + 0x58UL)
#define RCC_AHB2ENR_GPIOAEN (1UL << 0)
#define RCC_AHB2ENR_GPIOBEN (1UL << 1)
#define RCC_AHB2ENR_GPIOCEN (1UL << 2)

/* Registros GPIO */
#define GPIOA_BASE    (0x48000000UL)
#define GPIOA_MODER   REG32(GPIOA_BASE + 0x00UL)
#define GPIOA_PUPDR   REG32(GPIOA_BASE + 0x0CUL)
#define GPIOA_IDR     REG32(GPIOA_BASE + 0x10UL)
#define GPIOA_BSRR    REG32(GPIOA_BASE + 0x18UL)
#define GPIOA_AFRL    REG32(GPIOA_BASE + 0x20UL)

#define GPIOB_BASE    (0x48000400UL)
#define GPIOB_MODER   REG32(GPIOB_BASE + 0x00UL)
#define GPIOB_PUPDR   REG32(GPIOB_BASE + 0x0CUL)
#define GPIOB_IDR     REG32(GPIOB_BASE + 0x10UL)
#define GPIOB_BSRR    REG32(GPIOB_BASE + 0x18UL)

#define GPIOC_BASE    (0x48000800UL)
#define GPIOC_MODER   REG32(GPIOC_BASE + 0x00UL)
#define GPIOC_PUPDR   REG32(GPIOC_BASE + 0x0CUL)
#define GPIOC_IDR     REG32(GPIOC_BASE + 0x10UL)
#define GPIOC_BSRR    REG32(GPIOC_BASE + 0x18UL)

#define FLASH_BASE    (0x40022000UL)
#define FLASH_ACR     REG32(FLASH_BASE + 0x00UL)

/* Timer SysTick (1 ms) */
#define SYST_CSR      REG32(0xE000E010UL)
#define SYST_RVR      REG32(0xE000E014UL)
#define SYST_CVR      REG32(0xE000E018UL)

/* UART: USART2 (PA2 = TX, PA3 = RX, puente USB del ST-LINK) */
#define USART2_BASE   (0x40004400UL)
#define USART2_CR1    REG32(USART2_BASE + 0x00UL)
#define USART2_BRR    REG32(USART2_BASE + 0x0CUL)
#define USART2_ISR    REG32(USART2_BASE + 0x1CUL)
#define USART2_RDR    REG32(USART2_BASE + 0x24UL)
#define USART2_TDR    REG32(USART2_BASE + 0x28UL)

/* Pines Nativos Fijos del Display (Shield HW-262) */
#define SFTCLK_PIN_MASK (1UL << 8)  // PA8 (D7)
#define SDI_PIN_MASK    (1UL << 9)  // PA9 (D8)
#define LCHCLK_PIN_MASK (1UL << 5)  // PB5 (D4)

/* LED Verde Integrado de la Placa Nucleo (PA5) para simular la cerradura */
#define NUCLEO_LED_MASK (1UL << 5)

/* Módulo de voz DFPlayer Mini: USART1, solo TX en PB6 (D10) -> RX del módulo (con 1k en serie) */
#define RCC_APB2ENR   REG32(RCC_BASE + 0x60UL)
#define GPIOB_AFRL    REG32(GPIOB_BASE + 0x20UL)
#define USART1_BASE   (0x40013800UL)
#define USART1_CR1    REG32(USART1_BASE + 0x00UL)
#define USART1_BRR    REG32(USART1_BASE + 0x0CUL)
#define USART1_ISR    REG32(USART1_BASE + 0x1CUL)
#define USART1_TDR    REG32(USART1_BASE + 0x28UL)
#define DF_VOLUMEN    20      // 0 a 30

/* Timer TIM2 como contador de microsegundos (para medir el eco del ultrasonido) */
#define TIM2_BASE     (0x40000000UL)
#define TIM2_CR1      REG32(TIM2_BASE + 0x00UL)
#define TIM2_EGR      REG32(TIM2_BASE + 0x14UL)
#define TIM2_CNT      REG32(TIM2_BASE + 0x24UL)
#define TIM2_PSC      REG32(TIM2_BASE + 0x28UL)
#define TIM2_ARR      REG32(TIM2_BASE + 0x2CUL)

/* Sensor ultrasónico HC-SR04: TRIG = PA6 (D12), ECHO = PC7 (D9, con divisor 1k + 2k).
   ECHO va en D9 porque D10-D13 tienen un LED del shield que estorba como entrada. */
#define TRIG_MASK     (1UL << 6)
#define ECHO_MASK     (1UL << 7)
#define DIST_CERCA_CM 60      // a menos de esto, alguien se acerca
#define DIST_LEJOS_CM 90      // a más de esto, se alejó

/* 1 = imprime por UART qué fila y columnas detecta en cada tecla (para depurar) */
#define DIAGNOSTICO 1

/* Caracteres Especiales Ánodo Común */
#define CHAR_DASH 0xBF  // Guion '-'
#define CHAR_OFF  0xFF  // Apagado
#define CHAR_E    0x86  // 'E'
#define CHAR_R    0xAF  // 'r'
#define CHAR_O    0xC0  // 'O'
#define CHAR_P    0x8C  // 'P'
#define CHAR_N    0xC8  // 'n'
#define CHAR_L    0xC7  // 'L'
#define CHAR_C    0xC6  // 'C'

const uint8_t SEGMENTOS[] = {
    0xC0, 0xF9, 0xA4, 0xB0, 0x99, 0x92, 0x82, 0xF8, 0x80, 0x90 // 0 al 9
};

const uint8_t DIGITOS[] = { 0x01, 0x02, 0x04, 0x08 };

/* Mapeo del Teclado Matricial Seguro (Fila 3 en D6) */
const char TECLAS[4][4] = {
    {'D', 'C', 'B', 'A'},
    {'#', '9', '6', '3'},
    {'0', '8', '5', '2'},
    {'*', '7', '4', '1'}
};

/* CONFIGURACIÓN DE LA CONTRASEÑA DE LA CERRADURA */
const char CLAVE_CORRECTA[4] = {'1', '2', '3', '4'};
char claveIngresada[4] = {' ', ' ', ' ', ' '};
uint8_t pantallaBuffer[] = { CHAR_DASH, CHAR_DASH, CHAR_DASH, CHAR_DASH };

int estadoCerradura = 0; // 0 = Bloqueado esperando clave, 1 = Error temporal, 2 = Abierta

/* Timer: contador de milisegundos reales */
volatile uint32_t ms_ticks = 0;
uint32_t inicioBloqueo = 0;
uint8_t presente = 0;          // 1 = hay alguien cerca (ya se saludó)
uint8_t lejosContador = 0;
uint32_t ultimaMedida = 0;

void SysTick_Handler(void) {
    ms_ticks++;
}

void SysTick_Init(void) {
    SYST_RVR = 16000UL - 1UL;  // 16 MHz / 16000 = 1 ms
    SYST_CVR = 0;
    SYST_CSR = 7;              // reloj del core + interrupción + habilitar
}

void SystemClock_Config(void) {
    RCC_CR |= (1UL << 8); // HSI ON
    while ((RCC_CR & (1UL << 10)) == 0);
    FLASH_ACR = (FLASH_ACR & ~(7UL << 0)) | (0UL << 0);
    RCC_CFGR = (RCC_CFGR & ~(3UL << 0)) | (1UL << 0);
    while ((RCC_CFGR & (3UL << 2)) != (1UL << 2));
}

/* ---------------- UART ---------------- */
void UART_Init(void) {
    RCC_APB1ENR1 |= (1UL << 17);                                   // reloj USART2
    GPIOA_MODER = (GPIOA_MODER & ~(0xFUL << 4)) | (0xAUL << 4);    // PA2, PA3 = función alterna
    GPIOA_AFRL  = (GPIOA_AFRL & ~(0xFFUL << 8)) | (0x77UL << 8);   // AF7 = USART2
    USART2_BRR = 16000000UL / 9600UL;                              // 9600 baudios
    USART2_CR1 = (1UL << 0) | (1UL << 2) | (1UL << 3);             // UE, RE, TE
}

void UART_Print(const char *s) {
    while (*s) {
        while (!(USART2_ISR & (1UL << 7)));   // espera TXE
        USART2_TDR = (uint32_t)(*s++);
    }
}

void delay_us(volatile uint32_t us) {
    volatile uint32_t count = us * 3;
    while(count--) { __asm("nop"); }
}

/* ---------------- Voz (DFPlayer Mini) ---------------- */
void DF_Init(void) {
    RCC_APB2ENR |= (1UL << 14);                                      // reloj USART1
    GPIOB_MODER = (GPIOB_MODER & ~(3UL << 12)) | (2UL << 12);        // PB6 = función alterna
    GPIOB_AFRL  = (GPIOB_AFRL & ~(0xFUL << 24)) | (7UL << 24);       // AF7 = USART1_TX
    USART1_BRR = 16000000UL / 9600UL;
    USART1_CR1 = (1UL << 0) | (1UL << 3);                            // UE, TE
}

void DF_Send(uint8_t cmd, uint16_t param) {
    uint8_t f[10];
    f[0] = 0x7E; f[1] = 0xFF; f[2] = 0x06; f[3] = cmd; f[4] = 0x00;
    f[5] = (uint8_t)(param >> 8);
    f[6] = (uint8_t)(param & 0xFF);
    uint16_t suma = (uint16_t)(0xFF + 0x06 + cmd + f[5] + f[6]);
    uint16_t chk = (uint16_t)(0U - suma);
    f[7] = (uint8_t)(chk >> 8);
    f[8] = (uint8_t)(chk & 0xFF);
    f[9] = 0xEF;
    for (int i = 0; i < 10; i++) {
        while (!(USART1_ISR & (1UL << 7)));     // espera TXE
        USART1_TDR = f[i];
    }
}

void DF_Volume(uint8_t v) { DF_Send(0x06, v); }
void DF_Play(uint16_t n)  { DF_Send(0x12, n); }   // carpeta /mp3, archivo 000n.mp3

/* ---------------- Ultrasonido (HC-SR04) ---------------- */
void TIM2_Init(void) {
    RCC_APB1ENR1 |= (1UL << 0);        // reloj TIM2
    TIM2_PSC = 15;                     // 16 MHz / 16 = 1 MHz (1 tick = 1 us)
    TIM2_ARR = 0xFFFFFFFFUL;
    TIM2_EGR = 1;
    TIM2_CR1 = 1;                      // contador encendido
}

uint32_t medirDistanciaCm(void) {
    uint32_t tp;
    GPIOA_BSRR = TRIG_MASK << 16;
    tp = TIM2_CNT; while ((TIM2_CNT - tp) < 5);      // 5 us en bajo
    GPIOA_BSRR = TRIG_MASK;
    tp = TIM2_CNT; while ((TIM2_CNT - tp) < 20);     // pulso de 20 us (el sensor pide mínimo 10)
    GPIOA_BSRR = TRIG_MASK << 16;

    uint32_t t0 = TIM2_CNT;
    while (!(GPIOC_IDR & ECHO_MASK)) {              // espera que el eco suba
        if ((TIM2_CNT - t0) > 5000) return 999;   // 999 = el sensor no responde (el eco nunca sube)
    }
    uint32_t inicio = TIM2_CNT;
    while (GPIOC_IDR & ECHO_MASK) {                 // mide cuánto dura el eco
        if ((TIM2_CNT - inicio) > 6000) return 998; // 998 = el eco queda en alto (mal divisor) o nada cerca
    }
    return (TIM2_CNT - inicio) / 58;                // microsegundos -> cm
}

void shiftOut(uint8_t val) {
    for (int i = 0; i < 8; i++) {
        if (val & (1 << (7 - i))) {
            GPIOA_BSRR = SDI_PIN_MASK;
        } else {
            GPIOA_BSRR = SDI_PIN_MASK << 16;
        }
        delay_us(4);
        GPIOA_BSRR = SFTCLK_PIN_MASK << 16;
        delay_us(4);
        GPIOA_BSRR = SFTCLK_PIN_MASK;
        delay_us(4);
    }
}

void enviarDisplay(uint8_t segmentos, uint8_t posicion) {
    GPIOB_BSRR = LCHCLK_PIN_MASK << 16;
    delay_us(4);
    shiftOut(segmentos);
    shiftOut(posicion);
    delay_us(4);
    GPIOB_BSRR = LCHCLK_PIN_MASK;
    delay_us(4);
}

void setFila(int fila, int estado) {
    if (estado) {
        if (fila == 0) GPIOA_BSRR = (1UL << 10); // D2 (PA10)
        if (fila == 1) GPIOB_BSRR = (1UL << 3);  // D3 (PB3)
        if (fila == 2) GPIOB_BSRR = (1UL << 10); // D6 (PB10)
        if (fila == 3) GPIOB_BSRR = (1UL << 4);  // D5 (PB4)
    } else {
        if (fila == 0) GPIOA_BSRR = (1UL << 10) << 16;
        if (fila == 1) GPIOB_BSRR = (1UL << 3) << 16;
        if (fila == 2) GPIOB_BSRR = (1UL << 10) << 16;
        if (fila == 3) GPIOB_BSRR = (1UL << 4) << 16;
    }
}

int leerColumna(int col) {
    if (col == 0) return (GPIOA_IDR & (1UL << 4)) ? 1 : 0;  // A2 (PA4)
    if (col == 1) return (GPIOA_IDR & (1UL << 1)) ? 1 : 0;  // A1 (PA1) - movida desde A3 (PB0)
    if (col == 2) return (GPIOC_IDR & (1UL << 1)) ? 1 : 0;  // A4 (PC1)
    if (col == 3) return (GPIOC_IDR & (1UL << 0)) ? 1 : 0;  // A5 (PC0)
    return 1;
}

void resetClave(void) {
    for(int i=0; i<4; i++) {
        claveIngresada[i] = ' ';
        pantallaBuffer[i] = CHAR_DASH;
    }
}

void verificarContrasena(void) {
    int correcta = 1;
    for(int i=0; i<4; i++) {
        if(claveIngresada[i] != CLAVE_CORRECTA[i]) {
            correcta = 0;
            break;
        }
    }

    if (correcta) {
        estadoCerradura = 2; // Estado Abierto
        GPIOA_BSRR = NUCLEO_LED_MASK; // Enciende el LED de la puerta
        pantallaBuffer[0] = CHAR_O;
        pantallaBuffer[1] = CHAR_P;
        pantallaBuffer[2] = CHAR_E;
        pantallaBuffer[3] = CHAR_N;
        UART_Print("ABIERTO\r\n");
        DF_Play(3);   // "Bienvenida Karen, puerta abierta"
    } else {
        estadoCerradura = 1; // Estado de Error y Bloqueo
        inicioBloqueo = ms_ticks; // Inicia el penalizador (timer real)
        pantallaBuffer[0] = CHAR_E;
        pantallaBuffer[1] = CHAR_R;
        pantallaBuffer[2] = CHAR_R;
        pantallaBuffer[3] = CHAR_OFF;
        UART_Print("ERROR\r\n");
        DF_Play(2);   // "¿Tú sí eres Karen? Vuelve a digitar tu contraseña"
    }
}

/* Bloqueo total: lo pide el PC (la dueña lo ordena por Telegram).
   Estado 3 = ignora teclado y dígitos por UART; solo se sale con el comando 'U' del PC o con RESET. */
void bloqueoTotal(int activar) {
    if (activar) {
        estadoCerradura = 3;
        GPIOA_BSRR = NUCLEO_LED_MASK << 16;    // puerta cerrada
        pantallaBuffer[0] = CHAR_L;
        pantallaBuffer[1] = CHAR_O;
        pantallaBuffer[2] = CHAR_C;
        pantallaBuffer[3] = CHAR_DASH;
        UART_Print("BLOQUEO_TOTAL\r\n");
    } else {
        estadoCerradura = 0;
        resetClave();
        UART_Print("DESBLOQUEADO\r\n");
    }
}

void introducirTecla(char t) {
    if (t >= '0' && t <= '9') {
        // Desplaza los caracteres a la izquierda en memoria
        for(int i=0; i<3; i++) {
            claveIngresada[i] = claveIngresada[i+1];
            pantallaBuffer[i] = pantallaBuffer[i+1];
        }
        claveIngresada[3] = t;
        pantallaBuffer[3] = SEGMENTOS[t - '0'];
    }
    else if (t == '*' || t == 'A') {   // A = abrir (verificar clave)
        verificarContrasena(); // Valida los 4 dígitos introducidos
    }
    else if (t == '#' || t == 'B') {   // B = bloquear / borrar
        int estabaAbierta = (estadoCerradura == 2);
        resetClave(); // Limpia la pantalla
        estadoCerradura = 0;
        GPIOA_BSRR = NUCLEO_LED_MASK << 16; // Apaga el LED
        UART_Print("BLOQUEADO\r\n");
        if (estabaAbierta) DF_Play(4);   // "Puerta cerrada"
    }
}

int main(void) {
    SystemClock_Config();
    SysTick_Init();

    RCC_AHB2ENR |= RCC_AHB2ENR_GPIOAEN | RCC_AHB2ENR_GPIOBEN | RCC_AHB2ENR_GPIOCEN;
    (void)RCC_AHB2ENR;

    /* Configurar Salidas del Display y LED de la Placa Nucleo */
    GPIOA_MODER = (GPIOA_MODER & ~(3UL << (8 * 2UL))) | (1UL << (8 * 2UL));
    GPIOA_MODER = (GPIOA_MODER & ~(3UL << (9 * 2UL))) | (1UL << (9 * 2UL));
    GPIOB_MODER = (GPIOB_MODER & ~(3UL << (5 * 2UL))) | (1UL << (5 * 2UL));

    // Configura PA5 como salida (LED interno de la Nucleo)
    GPIOA_MODER = (GPIOA_MODER & ~(3UL << (5 * 2UL))) | (1UL << (5 * 2UL));
    GPIOA_BSRR = NUCLEO_LED_MASK << 16; // Apagado inicial

    // Sensor ultrasónico: TRIG = PA6 (D12) salida, ECHO = PC7 (D9) entrada
    GPIOA_BSRR = TRIG_MASK << 16;
    GPIOA_MODER = (GPIOA_MODER & ~(3UL << (6 * 2UL))) | (1UL << (6 * 2UL));
    GPIOC_MODER &= ~(3UL << (7 * 2UL));

    /* Configurar salidas de las Filas */
    GPIOA_MODER = (GPIOA_MODER & ~(3UL << (10 * 2UL))) | (1UL << (10 * 2UL));
    GPIOB_MODER = (GPIOB_MODER & ~(3UL << (3 * 2UL)))  | (1UL << (3 * 2UL));   // fila 1 = PB3 (D3)
    GPIOB_MODER = (GPIOB_MODER & ~(3UL << (10 * 2UL))) | (1UL << (10 * 2UL));
    GPIOB_MODER = (GPIOB_MODER & ~(3UL << (4 * 2UL)))  | (1UL << (4 * 2UL));

    /* Configurar entradas de las Columnas */
    GPIOA_MODER &= ~(3UL << (4 * 2UL));
    GPIOA_MODER &= ~(3UL << (1 * 2UL));   // PA1 (A1) = columna 1
    GPIOC_MODER &= ~(3UL << (1 * 2UL));
    GPIOC_MODER &= ~(3UL << (0 * 2UL));

    /* Resistencias PULL-UP en columnas */
    GPIOA_PUPDR = (GPIOA_PUPDR & ~(3UL << (4 * 2UL))) | (1UL << (4 * 2UL));
    GPIOA_PUPDR = (GPIOA_PUPDR & ~(3UL << (1 * 2UL))) | (1UL << (1 * 2UL));
    GPIOC_PUPDR = (GPIOC_PUPDR & ~(3UL << (1 * 2UL))) | (1UL << (1 * 2UL));
    GPIOC_PUPDR = (GPIOC_PUPDR & ~(3UL << (0 * 2UL))) | (1UL << (0 * 2UL));

    for(int f=0; f<4; f++) setFila(f, 1);

    UART_Init();   // después de configurar los GPIO (PA2/PA3 quedan en función alterna)
    UART_Print("CERRADURA LISTA\r\n");

    /* Timer de microsegundos y módulo de voz */
    TIM2_Init();
    DF_Init();
    while (ms_ticks < 2000) {              // el DFPlayer tarda ~2 s en arrancar
        for (int d = 0; d < 4; d++) {
            enviarDisplay(pantallaBuffer[d], DIGITOS[d]);
            delay_us(1000);
        }
    }
    DF_Volume(DF_VOLUMEN);

    while(1) {
        /* TIMER: fin del bloqueo por error tras 3 segundos reales */
        if (estadoCerradura == 1 && (ms_ticks - inicioBloqueo) >= 3000) {
            estadoCerradura = 0;
            resetClave();          // Vuelve a "----"
            UART_Print("LISTO\r\n");
        }

        /* SENSOR: detecta cuando alguien se acerca (mide cada 300 ms) */
        if ((ms_ticks - ultimaMedida) >= 300) {
            ultimaMedida = ms_ticks;
            uint32_t dist = medirDistanciaCm();
#if DIAGNOSTICO
            {
                static uint32_t ultimaImpresion = 0;
                if ((ms_ticks - ultimaImpresion) >= 1000) {   // 999 = el sensor no responde
                    ultimaImpresion = ms_ticks;
                    char b[] = "DIST=000 cm\r\n";
                    b[5] = (char)('0' + (dist / 100) % 10);
                    b[6] = (char)('0' + (dist / 10) % 10);
                    b[7] = (char)('0' + dist % 10);
                    UART_Print(b);
                }
            }
#endif
            if (dist < DIST_CERCA_CM) {
                lejosContador = 0;
                if (!presente) {
                    presente = 1;
                    if (estadoCerradura == 0) {
                        UART_Print("PRESENCIA\r\n");
                        DF_Play(1);   // "Bienvenida Karen, digita tu contraseña"
                    }
                }
            } else if (dist > DIST_LEJOS_CM) {
                if (lejosContador < 5) lejosContador++;
                if (lejosContador >= 5) presente = 0;   // ~1,5 s lejos: se fue
            }
        }

        /* ENTRADA UART: el PC también puede teclear la clave */
        if (USART2_ISR & (1UL << 5)) {          // RXNE: llegó un dato
            char c = (char)USART2_RDR;
            if (c == 'L') {
                bloqueoTotal(1);                // orden del PC: bloqueo total
            } else if (c == 'U') {
                if (estadoCerradura == 3) bloqueoTotal(0);   // orden del PC: desbloquear
            } else if (estadoCerradura != 1 && estadoCerradura != 3) {
                introducirTecla(c);
            }
        }

        /* ESCANEO SECUENCIAL DEL TECLADO (no en Error ni en Bloqueo total) */
        if (estadoCerradura != 1 && estadoCerradura != 3) {
            for (int f = 0; f < 4; f++) {
                setFila(f, 0);
                delay_us(50);   // tiempo para que las columnas se estabilicen

                // Lee las 4 columnas de una vez (bit en 1 = columna en bajo)
                uint8_t mascara = 0;
                for (int c = 0; c < 4; c++) {
                    if (leerColumna(c) == 0) mascara |= (1U << c);
                }

                if (mascara) {
#if DIAGNOSTICO
                    {
                        char b[] = "F? C????\r\n";
                        b[1] = (char)('0' + f);
                        for (int k = 0; k < 4; k++) b[4 + k] = (mascara & (1U << k)) ? '1' : '0';
                        UART_Print(b);
                    }
#endif
                    // Si hay varias columnas a la vez (columna fantasma),
                    // se toma la de más a la derecha
                    int c = 3;
                    while (!(mascara & (1U << c))) c--;

                    {
                        char tecla = TECLAS[f][c];
                        char eco[] = "TECLA=?\r\n";     // el PC la muestra como si la hubiera escrito
                        eco[6] = tecla;
                        UART_Print(eco);
                        introducirTecla(tecla);
                    }

                    // Antirrebotes activo manteniendo la imagen en pantalla
                    while(leerColumna(c) == 0) {
                        for(int d=0; d<4; d++) {
                            enviarDisplay(pantallaBuffer[d], DIGITOS[d]);
                            delay_us(1000);
                        }
                    }
                }
                setFila(f, 1);
            }
        }

        /* REFRESCAR PANTALLA CON MULTIPLEXACIÓN CONSTANTE */
        for(int d = 0; d < 4; d++) {
            enviarDisplay(pantallaBuffer[d], DIGITOS[d]);
            delay_us(1000);
        }
    }
    return 0;
}
