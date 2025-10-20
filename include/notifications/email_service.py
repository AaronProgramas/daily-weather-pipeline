"""
Email notification service for weather pipeline
"""
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage
from datetime import datetime
from typing import Dict, Optional
import pandas as pd
import matplotlib
matplotlib.use('Agg')  # Backend sem interface gráfica
import matplotlib.pyplot as plt
import seaborn as sns
from io import BytesIO
sns.set_style('darkgrid')

class EmailService:
    """Handles email notifications"""
    
    def __init__(self):
        """Initialize email service with environment variables"""
        self.smtp_host = os.getenv('SMTP_HOST', 'smtp.gmail.com')
        self.smtp_port = int(os.getenv('SMTP_PORT', 587))
        self.smtp_user = os.getenv('SMTP_USER')
        self.smtp_password = os.getenv('SMTP_PASSWORD')
        self.mail_from = os.getenv('SMTP_MAIL_FROM', self.smtp_user)
        # Support multiple recipients separated by comma
        mail_to = os.getenv('MAIL_TO', '')
        self.mail_to = [email.strip() for email in mail_to.split(',') if email.strip()]
    
    def send_weather_summary(
        self, 
        exec_date: str, 
        csv_path: str, 
        rows_inserted: int
    ) -> None:
        """
        Send weather summary email with charts
        
        Args:
            exec_date: Execution date (YYYY-MM-DD)
            csv_path: Path to CSV file with weather data
            rows_inserted: Number of rows loaded to Snowflake
        """
        # Read weather data
        df = pd.read_csv(csv_path)
        
        # Calculate summary statistics
        summary = self._calculate_summary(df)
        
        # Create charts
        chart_precip, chart_temp = self._create_weather_charts(df)
        
        # Create email with charts
        msg = self._create_email_message(exec_date, summary, rows_inserted, chart_precip, chart_temp)
        
        # Send email
        self._send_email(msg)
    
    def _calculate_summary(self, df: pd.DataFrame) -> Dict:
        """Calculate weather summary statistics"""
        return {
            'avg_temp': df['temperature_c'].mean(),
            'max_temp': df['temperature_c'].max(),
            'min_temp': df['temperature_c'].min(),
            'total_precip': df['precipitation_mm'].sum(),
            'avg_humidity': df['humidity_pct'].mean(),
            'avg_wind_speed': df.get('wind_speed_kmh', pd.Series([0])).mean(),
            'total_records': len(df)
        }
    
    def _create_weather_charts(self, df: pd.DataFrame) -> tuple:
        """Create precipitation and temperature charts"""
        try:
            charts = {}
            
            print("📊 Iniciando criação de gráficos...")
            print(f"DataFrame shape: {df.shape}")
            print(f"Colunas: {df.columns.tolist()}")
            
            # Preparar dados
            i = datetime.now()
            # Garantir que timestamp é datetime
            if not pd.api.types.is_datetime64_any_dtype(df['timestamp']):
                df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            # Filtrar dados do dia
            today_start = f"{i.year}-{i.month:02d}-{i.day:02d} 00:00:00"
            diario = df[df['timestamp'] >= today_start].copy()
            
            print(f"Registros do dia: {len(diario)}")
            
            if len(diario) == 0:
                print("⚠️ Nenhum dado encontrado para hoje")
                return None, None
            
            # Agregar por hora
            diario_horario = diario.set_index('timestamp').resample('H').agg({
                'precipitation_mm': 'sum',
                'temperature_c': 'mean'
            }).reset_index()
            diario_horario['hora'] = diario_horario['timestamp'].dt.hour
            
            print(f"Dados agregados por hora: {len(diario_horario)} registros")
            
            # Gráfico de Precipitação
            total_precip = diario_horario['precipitation_mm'].sum()
            print(f"Precipitação total: {total_precip}mm")
            
            if total_precip > 0:
                print("📊 Criando gráfico de precipitação...")
                fig_precip = plt.figure(figsize=(10, 5))
                ax = sns.barplot(
                    data=diario_horario,
                    x='hora',
                    y='precipitation_mm',
                    color='#3AC9BA'
                )
                ax.set_xticks(range(24))
                ax.set_xticklabels([f'{h:02d}h' for h in range(24)])
                plt.title('Precipitation by Hour', fontsize=14, fontweight='bold')
                plt.xlabel('Hour')
                plt.ylabel('Precipitation (mm)')
                plt.tight_layout()
                
                # Salvar em bytes
                buf_precip = BytesIO()
                plt.savefig(buf_precip, format='png', dpi=100, bbox_inches='tight')
                buf_precip.seek(0)
                plt.close(fig_precip)
                charts['precipitation'] = buf_precip
                print("✓ Gráfico de precipitação criado")
            else:
                print("ℹ️ Sem precipitação - gráfico não será gerado")
                charts['precipitation'] = None
            
            # Gráfico de Temperatura
            print("📊 Criando gráfico de temperatura...")
            fig_temp = plt.figure(figsize=(10, 5))
            ax2 = sns.lineplot(
                data=diario_horario,
                x='hora',
                y='temperature_c',
                color='#FF6B6B',
                linewidth=2.5,
                marker='h'
            )
            ax2.set_xticks(range(24))
            ax2.set_xticklabels([f'{h:02d}h' for h in range(24)])
            plt.title('Temperature by Hour', fontsize=14, fontweight='bold')
            plt.xlabel('Hour')
            plt.ylabel('Temperature (°C)')
            plt.grid(True, alpha=0.3)
            plt.tight_layout()
            
            # Salvar em bytes
            buf_temp = BytesIO()
            plt.savefig(buf_temp, format='png', dpi=100, bbox_inches='tight')
            buf_temp.seek(0)
            plt.close(fig_temp)
            charts['temperature'] = buf_temp
            print("✓ Gráfico de temperatura criado")
            
            return charts.get('precipitation'), charts.get('temperature')
            
        except Exception as e:
            print(f"❌ Erro ao criar gráficos: {e}")
            import traceback
            traceback.print_exc()
            return None, None
    
    def _create_email_message(
        self, 
        exec_date: str, 
        summary: Dict, 
        rows_inserted: int,
        chart_precip: Optional[BytesIO] = None,
        chart_temp: Optional[BytesIO] = None
    ):
        """Create formatted email message with charts"""
        msg = MIMEMultipart('related')
        msg['Subject'] = f'✓ Taquara Weather Data - {exec_date}'
        msg['From'] = self.mail_from
        msg['To'] = ', '.join(self.mail_to)  # Join list with comma
        
        # Weather emoji based on conditions
        weather_emoji = self._get_weather_emoji(summary)
        
        # Build chart HTML
        charts_html = ""
        if chart_precip:
            charts_html += """
            <div style="margin: 20px 0;">
                <img src="cid:chart_precipitation" style="max-width: 100%; height: auto; border-radius: 8px;">
            </div>
            """
        
        if chart_temp:
            charts_html += """
            <div style="margin: 20px 0;">
                <img src="cid:chart_temperature" style="max-width: 100%; height: auto; border-radius: 8px;">
            </div>
            """
        
        body = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                          color: white; padding: 20px; border-radius: 8px; }}
                .content {{ padding: 20px; }}
                .stats {{ background: #f7f9fc; padding: 15px; border-radius: 8px; margin: 15px 0; }}
                .stat-item {{ margin: 10px 0; }}
                .forecast {{ background: #e8f4f8; padding: 15px; border-radius: 8px; margin: 15px 0; }}
                .footer {{ color: #888; font-size: 12px; margin-top: 30px; text-align: center; }}
                .success {{ color: #28a745; font-weight: bold; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>{weather_emoji} Taquara Weather Report</h1>
                <p>Daily Weather Data Pipeline by Aaron Programas</p>
                <p>
                    <a href="https://github.com/AaronProgramas" target="_blank" rel="noopener noreferrer"
                       style="color: #ffffff; text-decoration: underline;">
                        GitHub - AaronProgramas
                    </a>
                </p>
            </div>
            
            <div class="content">
                <p><strong>Date:</strong> {exec_date}</p>
                <p><strong>Location:</strong> Taquara, Rio de Janeiro, Brazil</p>
                <p class="success">✓ Successfully loaded {rows_inserted} hourly records to Snowflake</p>
                
                <div class="stats">
                    <h3>📊 Today's Weather Statistics</h3>
                    <div class="stat-item">🌡️ <strong>Temperature:</strong> {summary['avg_temp']:.1f}°C (avg) | {summary['min_temp']:.1f}°C - {summary['max_temp']:.1f}°C</div>
                    <div class="stat-item">💧 <strong>Humidity:</strong> {summary['avg_humidity']:.0f}%</div>
                    <div class="stat-item">🌧️ <strong>Precipitation:</strong> {summary['total_precip']:.1f}mm</div>
                    <div class="stat-item">💨 <strong>Wind Speed:</strong> {summary['avg_wind_speed']:.1f} km/h (avg)</div>
                </div>
                
                <div class="forecast">
                    <h3>Today's Forecast Summary</h3>
                    <p>{self._generate_forecast_text(summary)}</p>
                </div>
                
                {charts_html}
                
                <div class="footer">
                    <p>Generated by Airflow Weather Pipeline</p>
                    <p>{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        msg_body = MIMEText(body, 'html')
        msg.attach(msg_body)
        
        # Attach charts
        if chart_precip:
            img_precip = MIMEImage(chart_precip.read())
            img_precip.add_header('Content-ID', '<chart_precipitation>')
            msg.attach(img_precip)
        
        if chart_temp:
            img_temp = MIMEImage(chart_temp.read())
            img_temp.add_header('Content-ID', '<chart_temperature>')
            msg.attach(img_temp)
        
        return msg
    
    def _get_weather_emoji(self, summary: Dict) -> str:
        """Get appropriate weather emoji based on conditions"""
        if summary['total_precip'] > 10:
            return "🌧️"
        elif summary['total_precip'] > 2:
            return "⛈️"
        elif summary['avg_temp'] > 30:
            return "☀️"
        elif summary['avg_temp'] < 18:
            return "🌤️"
        else:
            return "🌤️"
    
    def _generate_forecast_text(self, summary: Dict) -> str:
        """Generate human-readable forecast text"""
        texts = []
        
        # Temperature
        if summary['avg_temp'] > 30:
            texts.append("It's going to be a <strong>hot day</strong>!")
        elif summary['avg_temp'] < 18:
            texts.append("Expect <strong>cooler temperatures</strong> today.")
        else:
            texts.append("Temperature will be <strong>pleasant</strong> today.")
        
        # Rain
        if summary['total_precip'] > 10:
            texts.append("☔ <strong>Heavy rain expected</strong> - don't forget your umbrella!")
        elif summary['total_precip'] > 2:
            texts.append("🌦️ <strong>Light rain possible</strong> - bring an umbrella just in case.")
        else:
            texts.append("☀️ <strong>Dry weather</strong> expected.")
        
        # Humidity
        if summary['avg_humidity'] > 80:
            texts.append("High humidity will make it feel warmer.")
        
        return " ".join(texts)
    
    def _send_email(self, msg) -> None:
        """Send email via SMTP"""
        try:
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)
            
            print(f"✓ Email sent successfully to {', '.join(self.mail_to)}")
        except Exception as e:
            print(f"✗ Failed to send email: {e}")
            raise
    
    def send_error_notification(self, error_message: str, exec_date: str) -> None:
        """Send error notification email"""
        msg = MIMEMultipart('related')
        msg['Subject'] = f'⚠️ Weather Pipeline Failed - {exec_date}'
        msg['From'] = self.mail_from
        msg['To'] = ', '.join(self.mail_to)
        
        body = f"""
        <html>
        <body style="font-family: Arial, sans-serif;">
            <h2 style="color: #dc3545;">⚠️ Pipeline Execution Failed</h2>
            <p><strong>Date:</strong> {exec_date}</p>
            <p><strong>Time:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            <hr>
            <h3>Error Details:</h3>
            <pre style="background: #f8f9fa; padding: 15px; border-radius: 5px;">{error_message}</pre>
            <hr>
            <p style="color: #666;">Please check Airflow logs for more details.</p>
        </body>
        </html>
        """
        
        msg_body = MIMEText(body, 'html')
        msg.attach(msg_body)
        self._send_email(msg)


if __name__ == "__main__":
    # Test email service
    from dotenv import load_dotenv
    load_dotenv()
    
    service = EmailService()
    print(f"SMTP configured: {service.smtp_host}:{service.smtp_port}")
    print(f"From: {service.mail_from}")
    print(f"To: {service.mail_to}")