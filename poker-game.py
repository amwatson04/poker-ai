#IMPORTS
import random
import itertools


#BOTS
def call_bot_behaviour():
    return (IN_GAME_ACTIONS[2], 0)


#CONSTANTS
SMALL_BLIND = 5
BIG_BLIND = 10
START_STACK = 1000
BOT_BEHAVIOUR = {
    "Cookfish": call_bot_behaviour,
    "Bot1": call_bot_behaviour 
}
PLAYER_NAMES = list(BOT_BEHAVIOUR)
SUITS = "csdh"
RANKS = "23456789TJQKA"
HAND_NAMES = ["High card", "One pair", "Two pairs", "Set", "Straight", "Flush", "Fullhouse", "Four of a kind", "Straight-flush"]
IN_GAME_ACTIONS = ["FOLD", "CHECK", "CALL", "RAISE"]
DEAL_CARD = [3,1,1]

FULL_DECK = []
for i in RANKS:
    for j in SUITS:
        FULL_DECK.append(i+j)


#CLASS GAME
class Game:
    def __init__(self, names, start_stack, bots):
        self.player_cards = {}
        self.stacks = {}
        self.player_bid_stack = {}
        self.player_moved = set()
        self.players = names.copy()
        self.button = 0
        self.board = []
        self.pot = 0
        self.deck = []
        self.playing = True
        self.bots = bots.copy()
        self.hand_bids = {}
        self.min_raise = BIG_BLIND

        for player in names:
            self.player_cards[player] = []
            self.stacks[player] = start_stack

    def put_chips(self, player, amount):
        amount_bid = min(amount, self.stacks[player])

        self.hand_bids[player] += amount_bid
        self.stacks[player] -= amount_bid
        self.pot += amount_bid
        self.player_bid_stack[player] += amount_bid

    def new_hand(self):
        for player in self.player_cards:
            self.player_cards[player].clear()

        self.board.clear()
        self.pot = 0

        self.player_bid_stack.clear()
        self.hand_bids.clear()
        for player in self.players:
            self.player_bid_stack[player] = 0
            self.hand_bids[player] = 0

        self.deck = FULL_DECK.copy()
        random.shuffle(self.deck)

    def post_blinds(self):
        sb = self.small_blind_seat()
        bb = sb + 1

        self.put_chips(self.players[sb % len(self.players)], SMALL_BLIND)
        print(f"{self.players[sb % len(self.players)]} put {self.player_bid_stack[self.players[sb % len(self.players)]]}")

        self.put_chips(self.players[bb % len(self.players)], BIG_BLIND)
        print(f"{self.players[bb % len(self.players)]} put {self.player_bid_stack[self.players[bb % len(self.players)]]}")

    def bid(self):
        self.min_raise = BIG_BLIND

        if len(self.board) == 0:
            turn = self.small_blind_seat() + 2
        else:
            turn = self.button + 1

        while self.bid_continue():
            player = self.players[turn % len(self.players)]

            if (player in self.player_bid_stack) and (self.stacks[player] != 0):
                bid_action, bid_amount = self.bots[player]() 
                self.actions_poker(player, bid_action, bid_amount)
            
            turn += 1

        self.player_moved.clear()
        for player in self.player_bid_stack:
            self.player_bid_stack[player] = 0

    def deal_hole_cards(self):
        for _ in range(2):
            for player in self.player_cards:
                self.player_cards[player].append(self.deck.pop())

    def deal_board(self, n):
        for _ in range(n):
            self.board.append(self.deck.pop())

        print(" ".join(self.board))

    def showdown(self):
        for player in self.player_bid_stack:
            print(f"{player}: {" ".join(self.player_cards[player])}")
        while self.pot:
            candidates = {}
            for player in self.player_bid_stack:
                if self.hand_bids[player]!=0:
                    candidates[player] = self.player_cards[player]

            candidate_winners = find_winners(candidates, self.board)
            level = self.hand_bids[candidate_winners[0][0]]

            for player in candidate_winners:
                level = min(self.hand_bids[player[0]], level)

            prize = 0

            for player in self.hand_bids:
                prize_from_player = min(self.hand_bids[player], level)
                prize += prize_from_player
                self.hand_bids[player] -= prize_from_player
                self.pot -= prize_from_player

            candidate_names = []
            for player in candidate_winners:
                candidate_names.append(player[0])

            prize_av = prize // len(candidate_names)
            left_prize = prize - prize_av * len(candidate_names)
                
            for player in candidate_names:
                self.stacks[player] += prize_av
                if left_prize > 0:
                    self.stacks[player] += 1
                    left_prize -= 1
            
            if len(candidate_names) == 1:
                print(f"{candidate_winners[0][0]} won with the {HAND_NAMES[candidate_winners[0][1][0]]}")
            else:
                print(f"Players {", ".join(candidate_names)} tied with the {HAND_NAMES[candidate_winners[0][1][0]]}")

    def remove_busted(self):
        for player in list(self.stacks):
            if self.stacks[player] == 0:
                print(f"{player} lost")
                del self.stacks[player]
                del self.player_cards[player]
                if self.players.index(player) <= self.button:
                    self.button -= 1
                self.players.remove(player)

    def continue_distribution(self):
        if len(self.stacks) == 1:
            print(f"{list(self.stacks)[0]} won!")
            self.playing = False
        else:
            continue_game = input("One more distribution? (y/n) ")

            if continue_game == 'y':
                self.button = (self.button + 1) % len(self.players)

            elif continue_game == "n":
                self.playing = False

            else:
                print("Unrecognized text. Exiting...")
                self.playing = False

    def actions_poker(self, player, action, amount):
        if action not in IN_GAME_ACTIONS:
            raise ValueError(f"{player}: action is not identified {action}")
        if action == IN_GAME_ACTIONS[1] and self.to_call(player)!=0:
            action = IN_GAME_ACTIONS[0]
        if action == IN_GAME_ACTIONS[3] and amount < self.min_raise and amount < self.stacks[player] - self.to_call(player):
            action = IN_GAME_ACTIONS[2]

        if action == IN_GAME_ACTIONS[1] or (action == IN_GAME_ACTIONS[2] and self.to_call(player) == 0) or (action == IN_GAME_ACTIONS[0] and self.to_call(player) == 0): #CHECK
            print(f"{player} checked")

        elif action == IN_GAME_ACTIONS[0]: #FOLD
            del self.player_bid_stack[player]
            print(f"{player} folded")

        elif action == IN_GAME_ACTIONS[2] or (action == IN_GAME_ACTIONS[3] and self.to_call(player) >= self.stacks[player]): #CALL
            self.put_chips(player, self.to_call(player))
            print(f"{player} called")

        elif action == IN_GAME_ACTIONS[3]: #RAISE
            if self.min_raise < min(amount, self.stacks[player] - self.to_call(player)):
                self.min_raise = min(amount, self.stacks[player] - self.to_call(player))
            self.put_chips(player, self.to_call(player) + amount)
            self.player_moved.clear()
            print(f"{player} raised to {self.player_bid_stack[player]}")

        self.player_moved.add(player)

    def to_call(self, player):
        return max(self.player_bid_stack.values()) - self.player_bid_stack[player]

    def bid_continue(self):
        if len(self.player_bid_stack) == 1:
            return False
        else:
            for player in self.player_bid_stack:
                if self.to_call(player) == 0 and self.is_only_with_chips() and self.stacks[player] != 0:
                    return False 
                if self.stacks[player] != 0 and (player not in self.player_moved):
                    return True
            else:
                return False

    def win_by_fold(self):
        player = list(self.player_bid_stack)[0]
        
        print(f"{player} won {self.pot} (others fold)")

        self.stacks[player] += self.pot
        self.pot = 0

    def deal_board_and_bid(self):
        for cards_count in DEAL_CARD:
            if len(self.player_bid_stack) == 1:
                break
            else:
                self.deal_board(cards_count)
                self.bid()

    def show_player_stacks(self):
        player_stack = []
        for player in self.stacks:
            player_stack.append(f"{player}: {self.stacks[player]}")

        print(" | ".join(player_stack))

    def finish_hand(self):
        if len(self.player_bid_stack) == 1:
            self.win_by_fold()
        else:
            self.showdown()

    def small_blind_seat(self):
        if len(self.stacks) == 2:
            return self.button
        else:
            return self.button + 1

    def is_only_with_chips(self):
        player_w_chips = 0
        for player in self.player_bid_stack:
            if self.stacks[player] == 0:
                continue
            else:
                player_w_chips += 1

        if player_w_chips == 1:
            return True
        else:
            return False


#FUNCTIONS
def find_winners(player_cards, board):
    hand_comb = []
    winners = []

    for player in player_cards:
        hand_cards = []
        cards = board + player_cards[player]

        for card in cards:
            hand_cards.append(value(card))

        hand_comb.append((player, best(hand_cards)))

    ranking = sorted(hand_comb, key=lambda combo: combo[1], reverse = True)

    for player in ranking:
        if winners:
            if winners[0][1] == player[1]:
                winners.append(player)
        else:
            winners.append(player)
    return winners

def value(card):
    card_nominal = RANKS.index(card[0]) + 2
    card_suit = SUITS.index(card[1])

    return (card_nominal,card_suit)

def category(five_cards):

    flush_test = five_cards[0][1]
    flush = True
    straight_test = []
    straight = True
    repetitions = {}

    for i in range(5):
        if five_cards[i][1] != flush_test:
            flush = False

        if five_cards[i][0] in repetitions:
            repetitions[five_cards[i][0]] += 1
        else:
            repetitions[five_cards[i][0]] = 1

        straight_test.append(five_cards[i][0])

    straight_test.sort()

    if straight_test == [2,3,4,5,14]:
        straight_test = [1,2,3,4,5]

    if (len(set(straight_test)) != len(straight_test)) or (straight_test[-1] - straight_test[0] != 4):
        straight = False

    order = sorted(repetitions, key=lambda nom: (repetitions[nom], nom), reverse = True)    

    if flush and straight:
        return (8,straight_test[-1])
    elif repetitions[order[0]] == 4:
        return (7, order[0], order[1])
    elif repetitions[order[0]] == 3 and repetitions[order[1]] == 2:
        return (6, order[0], order[1])
    elif flush:
        return (5, order[0], order[1], order[2], order[3], order[4])
    elif straight:
        return (4, straight_test[-1])
    elif repetitions[order[0]] == 3 and len(order) == 3:
        return (3, order[0], order[1], order[2])
    elif repetitions[order[0]] == 2 and repetitions[order[1]] == 2 and len(order) == 3:
        return (2, order[0], order[1], order[2])
    elif repetitions[order[0]] == 2 and len(order) == 4:
        return (1, order[0], order[1], order[2], order[3])
    else:
        return (0, order[0], order[1], order[2], order[3], order[4])

def best(seven_cards):
    hand_combinations = []

    for comb in itertools.combinations(seven_cards, 5):
        hand_combinations.append(category(comb))

    best_hand = max(hand_combinations)

    return best_hand


#GAME
poker = Game(PLAYER_NAMES, START_STACK, BOT_BEHAVIOUR)

while poker.playing:

    poker.new_hand()

    poker.post_blinds()

    poker.deal_hole_cards()

    poker.bid()

    poker.deal_board_and_bid()

    poker.finish_hand()

    poker.show_player_stacks()

    poker.remove_busted()

    poker.continue_distribution()