/*
ADCReadData.cpp - Bookworm-compatible version using Linux spidev + gpiod
  
Replaces wiringPi with direct Linux kernel interfaces for
Raspberry Pi OS Bookworm (kernel 6.x) compatibility.

Compile with:
    g++ -fPIC -Wall -Wextra -shared -o ADCReadData.so ADCReadData.cpp -lgpiod

Install dependency:
    sudo apt install libgpiod-dev
*/

#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <string.h>
#include <fcntl.h>
#include <sys/ioctl.h>
#include <linux/spi/spidev.h>
#include <gpiod.h>
#include <ctime>
#include <time.h>
#include <sys/time.h>
#include <math.h>
#include <map>
#include <iostream>
using namespace std;

// BCM GPIO pin numbers
// wiringPi 0 = BCM 17 (ADC_RDY/DRDY)
// wiringPi 2 = BCM 27 (SYNC_PWRDN)
// wiringPi 3 = BCM 22 (ADC_CS)
#define BCM_ADC_RDY     17
#define BCM_SYNC_PWRDN  27
#define BCM_ADC_CS      22

#define MAX_MUX_CHANNELS 8

#define WAKEUP          0xFF
#define RDATA           0x01
#define SYNC_CMD        0xFC
#define WREG            0x50
#define RREG            0x10
#define SELFCAL         0xF0
#define SELFOCAL        0xF1
#define SELFGCAL        0xF2
#define SYSOCAL         0xF3
#define SYSGCAL         0xF4

#define STATUS_REG      0x00
#define MUX_REG         0x01
#define ADCON_REG       0x02
#define DRATE_REG       0x03

#define MUX_SETTLE_USEC 1
#define SOME_LARGE_ERROR_VALUE 1.0e10

class CPPClass
{
public:
    // GPIO via libgpiod
    struct gpiod_chip *chip;
    struct gpiod_line *line_drdy;
    struct gpiod_line *line_sync;
    struct gpiod_line *line_cs;

    // SPI via spidev
    int spi_fd;

    int CHANNEL = 0,
        NumMuxes,
        RPIBoardRev = 1,
        FactoryID,
        MuxSettleTime = MUX_SETTLE_USEC;

    unsigned char ChannelGains[MAX_MUX_CHANNELS],
                  CurrentGain = 1,
                  MuxReg[MAX_MUX_CHANNELS],
                  buffer[4];

    double VRef = 2.5, VoltsPerBit = 0.0,
           VoltsPerBitChannel[MAX_MUX_CHANNELS],
           Readings[MAX_MUX_CHANNELS],
           y0[MAX_MUX_CHANNELS],
           x0[MAX_MUX_CHANNELS],
           gain[MAX_MUX_CHANNELS],
           SampleTime, StartTime, CurrentTime, NextSampleTime;

    bool Restart = true,
         SystemFail = false,
         CalOn = true;

    std::map<int,unsigned char> SampleRate = {
        {30000,0xF0}, {15000,0xE0}, {7500,0xD0}, {3750,0xC0},
        {2000,0xB0},  {1000,0xA1},  {500,0x92},  {100,0x82},
        {60,0x72},    {50,0x63},    {30,0x53},    {25,0x43},
        {15,0x33},    {10,0x23},    {5,0x13},     {2,0x03}
    };

    CPPClass() {
        chip = nullptr;
        line_drdy = nullptr;
        line_sync = nullptr;
        line_cs = nullptr;
        spi_fd = -1;
    }

    ~CPPClass() {
        if (line_cs) gpiod_line_release(line_cs);
        if (line_sync) gpiod_line_release(line_sync);
        if (line_drdy) gpiod_line_release(line_drdy);
        if (chip) gpiod_chip_close(chip);
        if (spi_fd >= 0) close(spi_fd);
    }

    inline double timesec() {
        struct timeval tv;
        gettimeofday(&tv, NULL);
        return (double)tv.tv_sec + (double)tv.tv_usec * 1.0e-6;
    }

    // --- Low-level GPIO helpers ---
    inline void gpio_write(struct gpiod_line *line, int value) {
        gpiod_line_set_value(line, value);
    }

    inline int gpio_read(struct gpiod_line *line) {
        return gpiod_line_get_value(line);
    }

    // --- SPI transfer (full-duplex, like wiringPiSPIDataRW) ---
    int spi_transfer(unsigned char *data, int len) {
        struct spi_ioc_transfer tr;
        memset(&tr, 0, sizeof(tr));
        tr.tx_buf = (unsigned long)data;
        tr.rx_buf = (unsigned long)data;
        tr.len = len;
        tr.speed_hz = 1500000;  // 1.5 MHz, same as original
        tr.bits_per_word = 8;
        return ioctl(spi_fd, SPI_IOC_MESSAGE(1), &tr);
    }

    int Init(int rate = 2000) {
        // --- Initialize GPIO via libgpiod ---
        chip = gpiod_chip_open_by_name("gpiochip0");
        if (!chip) {
            printf("   ERROR: Cannot open GPIO chip\n");
            return 0;
        }
        printf("   GPIO chip opened successfully\n");

        // DRDY pin - input with pull-up
        line_drdy = gpiod_chip_get_line(chip, BCM_ADC_RDY);
        if (!line_drdy || gpiod_line_request_input_flags(line_drdy, "adc_drdy",
                GPIOD_LINE_REQUEST_FLAG_BIAS_PULL_UP) < 0) {
            printf("   ERROR: Cannot setup DRDY pin (BCM %d)\n", BCM_ADC_RDY);
            return 0;
        }

        // SYNC/PWRDN pin - output, initially HIGH
        line_sync = gpiod_chip_get_line(chip, BCM_SYNC_PWRDN);
        if (!line_sync || gpiod_line_request_output(line_sync, "adc_sync", 1) < 0) {
            printf("   ERROR: Cannot setup SYNC pin (BCM %d)\n", BCM_SYNC_PWRDN);
            return 0;
        }

        // CS pin - output, initially HIGH
        line_cs = gpiod_chip_get_line(chip, BCM_ADC_CS);
        if (!line_cs || gpiod_line_request_output(line_cs, "adc_cs", 1) < 0) {
            printf("   ERROR: Cannot setup CS pin (BCM %d)\n", BCM_ADC_CS);
            return 0;
        }
        printf("   GPIO pins configured (DRDY=BCM%d, SYNC=BCM%d, CS=BCM%d)\n",
               BCM_ADC_RDY, BCM_SYNC_PWRDN, BCM_ADC_CS);

        // --- Initialize SPI via spidev ---
        spi_fd = open("/dev/spidev0.0", O_RDWR);
        if (spi_fd < 0) {
            printf("   ERROR: Cannot open /dev/spidev0.0\n");
            return 0;
        }

        unsigned char spi_mode = SPI_MODE_1;  // Mode 1, same as original
        unsigned int spi_speed = 1500000;     // 1.5 MHz, same as original
        unsigned char spi_bits = 8;

        ioctl(spi_fd, SPI_IOC_WR_MODE, &spi_mode);
        ioctl(spi_fd, SPI_IOC_WR_MAX_SPEED_HZ, &spi_speed);
        ioctl(spi_fd, SPI_IOC_WR_BITS_PER_WORD, &spi_bits);
        printf("   SPI initialized: mode=%d, speed=%d Hz\n", spi_mode, spi_speed);

        // --- Initialize ADC (same logic as original) ---
        CurrentGain = 1;
        for (int i = 0; i < MAX_MUX_CHANNELS; i++) {
            ChannelGains[i] = 1;
            VoltsPerBitChannel[i] = SetGain(1);
            x0[i] = 0.0;
            y0[i] = 0.0;
            gain[i] = 1.0;
        }

        // Read Factory ID
        gpio_write(line_cs, 0);
        usleep(10);
        buffer[0] = RREG | STATUS_REG; buffer[1] = 0x00;
        spi_transfer(buffer, 2);
        usleep(10000);
        spi_transfer(buffer, 1);
        gpio_write(line_cs, 1);
        FactoryID = buffer[0] >> 4;
        printf("   Factory ID is %x\n", FactoryID);
        usleep(10000);

        // Setup internal Sample Frequency
        gpio_write(line_cs, 0);
        usleep(10);
        buffer[0] = WREG | DRATE_REG; buffer[1] = 0x00; buffer[2] = SampleRate[rate];
        spi_transfer(buffer, 3);
        gpio_write(line_cs, 1);
        printf("   ADC Internal sampling rate set to %d SPS (0x%x)\n", rate, SampleRate[rate]);
        usleep(10000);

        usleep(10000);

        if (!OffsetAndGainSelfCal(true))
            return 0;
        usleep(10000);

        return 1;
    }

    int ReturnRPIBoardNumber() { return RPIBoardRev; }
    int ReturnADCFactoryID() { return FactoryID; }

    bool WaitForDRDY(const char *Msg) {
        double t = timesec();
        while (gpio_read(line_drdy) == 1) {
            if (timesec() - t > 1.2) {
                printf("   Error executing %s\n   Timeout on ADC_RDY\n", Msg);
                for (int i = 0; i < MAX_MUX_CHANNELS; i++)
                    Readings[i] = SOME_LARGE_ERROR_VALUE;
                return false;
            }
        }
        return true;
    }

    bool PerformCal(unsigned char CalCmd, const char *Msg) {
        gpio_write(line_cs, 0);
        usleep(1);
        buffer[0] = CalCmd;
        spi_transfer(buffer, 1);
        gpio_write(line_cs, 1);
        return WaitForDRDY(Msg);
    }

    bool OffsetAndGainSelfCal(bool showMsg = false) {
        bool val = PerformCal(SELFCAL, "Self-Offset and Self-Gain calibration");
        if (!val) return false;
        if (showMsg) printf("   Self-Offset and Self-Gain calibration complete...\n");
        return true;
    }

    bool OffsetSelfCal(bool showMsg = false) {
        bool val = PerformCal(SELFOCAL, "Offset Self-Calibration");
        if (val && showMsg) printf("   Offset self-calibration complete...\n");
        return val;
    }

    bool GainSelfCal(bool showMsg = false) {
        bool val = PerformCal(SELFGCAL, "Gain Self-Calibration");
        if (val && showMsg) printf("   Gain self-calibration complete...\n");
        return val;
    }

    void SetVRef(double _VRef) {
        VRef = _VRef;
        for (int i = 0; i < MAX_MUX_CHANNELS; i++) {
            VoltsPerBitChannel[i] = 2.0 * VRef / (ChannelGains[i] * 8388607.0);
        }
        OffsetAndGainSelfCal();
    }

    void SetMuxChannels(unsigned char A, unsigned char B, unsigned char C,
                        unsigned char D, unsigned char E, unsigned char F,
                        unsigned char G, unsigned char H) {
        MuxReg[0] = A; MuxReg[1] = B; MuxReg[2] = C; MuxReg[3] = D;
        MuxReg[4] = E; MuxReg[5] = F; MuxReg[6] = G; MuxReg[7] = H;
        NumMuxes = 0;
        for (int i = 0; i < MAX_MUX_CHANNELS; i++) {
            x0[i] = 0.0; y0[i] = 0.0; gain[i] = 1.0;
            if (MuxReg[i] != 0xFF) NumMuxes++;
            else break;
        }
    }

    void SetChannelGains(unsigned char A, unsigned char B, unsigned char C,
                         unsigned char D, unsigned char E, unsigned char F,
                         unsigned char G, unsigned char H) {
        ChannelGains[0] = A; ChannelGains[1] = B; ChannelGains[2] = C; ChannelGains[3] = D;
        ChannelGains[4] = E; ChannelGains[5] = F; ChannelGains[6] = G; ChannelGains[7] = H;
    }

    void SetSampleTime(double _SampleTime) {
        SampleTime = _SampleTime;
    }

    double SetGain(unsigned char Gain) {
        VoltsPerBit = 2.0 * VRef / (Gain * 8388607.0);
        buffer[0] = WREG | ADCON_REG; buffer[1] = 0x00;
        switch (Gain) {
            case 1:   buffer[2] = 0x20; break;
            case 2:   buffer[2] = 0x21; break;
            case 4:   buffer[2] = 0x22; break;
            case 8:   buffer[2] = 0x23; break;
            case 16:  buffer[2] = 0x24; break;
            case 32:  buffer[2] = 0x25; break;
            case 64:  buffer[2] = 0x26; break;
            case 128: buffer[2] = 0x26; break;
            default:  buffer[2] = 0x20; break;
        }
        gpio_write(line_cs, 0);
        usleep(2);
        spi_transfer(buffer, 3);
        gpio_write(line_cs, 1);
        return VoltsPerBit;
    }

    void SetCalibration(unsigned char MuxChannel, double CalUL, double VUL, double CalLL, double VLL) {
        y0[MuxChannel] = CalLL;
        x0[MuxChannel] = VLL;
        gain[MuxChannel] = (CalUL - CalLL) / (VUL - VLL);
    }

    void SetCalOn(int on) { CalOn = on == 1; }

    void setMuxChannel(int muxnum) {
        gpio_write(line_cs, 0);
        usleep(2);
        buffer[0] = WREG | MUX_REG;
        buffer[1] = 0x00;
        buffer[2] = MuxReg[muxnum];
        spi_transfer(buffer, 3);
        gpio_write(line_cs, 1);
        usleep(2);
    }

    void ReadData() {
        if (SystemFail) return;
        int val;
        for (int i = 0; i < NumMuxes; i++) {
            if (CurrentGain != ChannelGains[i]) {
                CurrentGain = ChannelGains[i];
                VoltsPerBitChannel[i] = SetGain(CurrentGain);
                GainSelfCal();
            }
            // Set MUX Channel
            gpio_write(line_cs, 0);
            buffer[0] = 0x51; buffer[1] = 0x00; buffer[2] = MuxReg[i];
            spi_transfer(buffer, 3);
            gpio_write(line_cs, 1);

            // SYNC pulse
            gpio_write(line_sync, 0);
            usleep(1);
            gpio_write(line_sync, 1);

            // Wait for DRDY
            while (gpio_read(line_drdy) == 1) { }

            // Read data
            gpio_write(line_cs, 0);
            usleep(2);
            buffer[0] = 0x01;
            spi_transfer(buffer, 1);
            usleep(20);
            spi_transfer(buffer, 3);
            gpio_write(line_cs, 1);

            val = (buffer[0] << 16) | (buffer[1] << 8) | buffer[2];
            Readings[i] = ((-(val & 0x800000) + (val & 0x7FFFFF)) * VoltsPerBitChannel[i]);
        }
    }

    double GetReading(int i) {
        if (CalOn)
            return y0[i] + gain[i] * (Readings[i] - x0[i]);
        return Readings[i];
    }

    // FIXED: Drift-free timing
    double GetRealDelay() {
        double now = timesec();
        if (Restart) {
            StartTime = now;
            NextSampleTime = now + SampleTime;
            return SampleTime;
        }
        double delay = NextSampleTime - now;
        NextSampleTime += SampleTime;

        if (delay < 0.0) {
            // Fallen behind - reset to now
            NextSampleTime = now + SampleTime;
            return 0.000001;
        }
        return delay;
    }

    void SetMuxSettleTime(int delayusec) {
        MuxSettleTime = delayusec;
        printf("MuxSettleTime = %d\n", MuxSettleTime);
    }

    double GetUpdateTime() {
        if (Restart) {
            Restart = false;
            return 0.0;
        }
        return timesec() - StartTime;
    }

    void SetRestart() { Restart = true; }
};

// Python interface (identical signatures to original)
extern "C" {
    CPPClass* CPPClass_py() { return new CPPClass(); }
    int Init(CPPClass* c) { return c->Init(); }
    int ReturnADCFactoryID(CPPClass* c) { return c->ReturnADCFactoryID(); }
    int ReturnRPIBoardNumber(CPPClass* c) { return c->ReturnRPIBoardNumber(); }
    void SetSampleTime(CPPClass* c, double t) { c->SetSampleTime(t); }
    void SetRestart(CPPClass* c) { c->SetRestart(); }
    double GetReading(CPPClass* c, int i) { return c->GetReading(i); }
    double GetRealDelay(CPPClass* c) { return c->GetRealDelay(); }
    void SetMuxSettleTime(CPPClass* c, int d) { c->SetMuxSettleTime(d); }
    double GetUpdateTime(CPPClass* c) { return c->GetUpdateTime(); }
    void ReadData(CPPClass* c) { c->ReadData(); }
    void OffsetAndGainCal(CPPClass* c) { c->OffsetAndGainSelfCal(); }
    void SetVRef(CPPClass* c, double v) { c->SetVRef(v); }
    void SetMuxChannels(CPPClass* c, unsigned char A, unsigned char B,
                        unsigned char C, unsigned char D, unsigned char E,
                        unsigned char F, unsigned char G, unsigned char H) {
        c->SetMuxChannels(A, B, C, D, E, F, G, H);
    }
    void SetCalibration(CPPClass* c, unsigned char ch, double CalUL, double VUL, double CalLL, double VLL) {
        c->SetCalibration(ch, CalUL, VUL, CalLL, VLL);
    }
    void SetChannelGains(CPPClass* c, unsigned char A, unsigned char B,
                         unsigned char C, unsigned char D, unsigned char E,
                         unsigned char F, unsigned char G, unsigned char H) {
        c->SetChannelGains(A, B, C, D, E, F, G, H);
    }
    void SetCalOn(CPPClass* c, int on) { c->SetCalOn(on); }
}