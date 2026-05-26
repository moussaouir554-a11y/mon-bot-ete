import discord
import random
import json
import os
from discord.ext import commands
from flask import Flask
from threading import Thread

# --- MINI SERVEUR WEB POUR RENDER ---
app = Flask('')

@app.route('/')
def home():
    return "Le bot est en vie !"

def run():
    app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = Thread(target=run)
    t.start()
# -------------------------------------

intents = discord.Intents.default()
intents.message_content = True
intents.reactions = True

bot = commands.Bot(command_prefix="!", intents=intents)

CHANNELS_ALLOWED = ["『💬』général", "『💬』général-bs", "『📸』médias"]
COMMANDS_CHANNEL = "『💬』commandes"

EMOJIS_DATA = {
    "🌴": {"points": 15, "weight": 25},
    "🤿": {"points": 25, "weight": 20},
    "☀️": {"points": 30, "weight": 20},
    "🐬": {"points": 45, "weight": 15},
    "🏝️": {"points": 50, "weight": 12},
    "🐚": {"points": 80, "weight": 7},
    "🦀": {"points": 150, "weight": 1}
}

msg_counters = {ch: 0 for ch in CHANNELS_ALLOWED}
msg_targets = {ch: random.randint(20, 30) for ch in CHANNELS_ALLOWED}
active_drops = {}

def load_scores():
    if os.path.exists("scores.json"):
        with open("scores.json", "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_scores(scores):
    with open("scores.json", "w", encoding="utf-8") as f:
        json.dump(scores, f, indent=4, ensure_ascii=False)

@bot.event
async def on_ready():
    print(f"✅ Le bot {bot.user} est en ligne et prêt !")

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    channel_name = message.channel.name
    if channel_name in CHANNELS_ALLOWED:
        msg_counters[channel_name] += 1

        if msg_counters[channel_name] >= msg_targets[channel_name]:
            msg_counters[channel_name] = 0
            msg_targets[channel_name] = random.randint(20, 30)

            emojis = list(EMOJIS_DATA.keys())
            weights = [EMOJIS_DATA[e]["weight"] for e in emojis]
            chosen_emoji = random.choices(emojis, weights=weights, k=1)[0]
            points = EMOJIS_DATA[chosen_emoji]["points"]

            drop_msg = await message.channel.send(
                f"🚨 **ÉVÉNEMENT EXPRESS !** 🚨\nSoyez le premier à cliquer sur la réaction {chosen_emoji} pour gagner **{points} points** !"
            )
            await drop_msg.add_reaction(chosen_emoji)
            active_drops[drop_msg.id] = {"emoji": chosen_emoji, "points": points}

    await bot.process_commands(message)

@bot.event
async def on_raw_reaction_add(payload):
    if payload.user_id == bot.user.id:
        return

    if payload.message_id in active_drops:
        drop_info = active_drops[payload.message_id]
        
        if str(payload.emoji) == drop_info["emoji"]:
            del active_drops[payload.message_id]

            channel = bot.get_channel(payload.channel_id)
            user = bot.get_user(payload.user_id) or await bot.fetch_user(payload.user_id)

            scores = load_scores()
            user_id_str = str(payload.user_id)
            scores[user_id_str] = scores.get(user_id_str, 0) + drop_info["points"]
            save_scores(scores)

            await channel.send(
                f"🎉 Félicitations {user.mention} ! Tu as été le plus rapide et tu gagnes **{drop_info['points']} points** ! (Total : {scores[user_id_str]} pts)"
            )

@bot.command(name="points")
async def check_points(ctx):
    if ctx.channel.name != COMMANDS_CHANNEL:
        try:
            await ctx.message.delete()
            await ctx.author.send(f"❌ La commande `!points` doit être utilisée uniquement dans le salon `#{COMMANDS_CHANNEL}`.")
        except:
            pass
        return

    scores = load_scores()
    user_id_str = str(ctx.author.id)
    user_points = scores.get(user_id_str, 0)
    await ctx.send(f"👤 {ctx.author.mention}, tu as actuellement **{user_points} points**.")

@bot.command(name="top")
@commands.has_permissions(administrator=True)
async def leaderboard(ctx):
    scores = load_scores()
    sorted_scores = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    
    embed = discord.Embed(
        title="🏆 CLASSEMENT DE L'ÉVÉNEMENT D'ÉTÉ 🏆",
        description="Voici la liste des joueurs en tête de la compétition et les lots sécurisés !",
        color=discord.Color.orange()
    )
    
    rewards = [
        "🎁 *Nitro basique pendant 1 mois*",
        "🎁 *Ajouter le Goat Mitteg sur Brawl Stars*",
        "🎁 *Rôle spécial sur le serveur Suprême*",
        "🎁 *Skin Kit Calico*",
        "🎁 *Skin Kit siamois*"
    ]
    
    leaderboard_text = ""
    medals = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣"]
    
    for i, (user_id, score) in enumerate(sorted_scores[:5]):
        try:
            user = await bot.fetch_user(int(user_id))
            username = user.name
        except:
            username = f"Joueur ({user_id})"
        
        leaderboard_text += f"{medals[i]} **{username}** : {score} points\n┗ ➔ {rewards[i]}\n\n"
        
    if not leaderboard_text:
        leaderboard_text = "*Aucun point marqué pour l'instant !*"
        
    embed.add_field(name="📊 Le Top 5 Actuel & Récompenses", value=leaderboard_text, inline=False)
    embed.set_footer(text=f"Mise à jour en direct • Tapez !points dans #{COMMANDS_CHANNEL}")

    await ctx.message.delete()
    await ctx.send(embed=embed)

# Lance le serveur web puis le bot
keep_alive()
bot.run(os.environ.get("DISCORD_TOKEN")