# Iron Dragon

  
  ## Description
   
   A web based fighting game built with JavaScript and HTML canvas. Play **1 player vs. the CPU** (Easy / Normal / Hard)
   or **2 players** on one keyboard, one touch screen, or two gamepads.
   <br>
   The game scales to any screen, has on-screen touch controls for phones and tablets, and plays synthesized
   sound effects and music (Web Audio API, so there are no audio files to download).
   <br>
   There are two characters available, Samurai Mack (player one) and Kenji (player two). Each character has unique strengths and weaknesses which allows players to create their own winning strategy!
   
 
  ## Table of Contents
  - [Description](#description)
  - [Documentation](#documentation)
  - [Usage](#usage)
  - [Screenshot](#screenshot)
  - [Features](#features)
  - [License](#license)

  ## Documentation
  ![Documentation](./assets/images/playerControls2.jpg) 
  <br>
  ![Documentation](./assets/images/refreshRestart2.jpg) 


  ## Usage

  ### As a user, I want to: 
  * Play a web based two player fighting game.
  * Control movement and attacks for each player sprite simultaneously using one standard QWERTY keyboard. 
  * See a unique sprite animation that confirms each time that player sustains attack damage. 
  * View counters that display each player's remaining health and the time remaining. 
  * Choose to play as a certain character based on each character's strengths and weaknesses. 
  * See unique sprite animations that correspond to the character's movements. 

 

  ## Controls

  | | Player 1 (Mack) | Player 2 (Kenji) |
  |---|---|---|
  | Move | `A` / `D` | `←` / `→` |
  | Jump | `W` | `↑` |
  | Attack | `Space` (or `S`) | `↓` |

  * In 1-player mode, either key set controls Mack.
  * `Esc` / `P` pause, `M` toggles sound effects, `N` toggles music.
  * Touch screens get on-screen buttons (in 2-player mode each player gets a set on their side of the screen).
  * Gamepads: d-pad/stick to move, A to jump, X/B/RB to attack, Start to pause.

  ## Screenshot
  ![Screenshot](./assets/images/gameplay_2.gif)
  <br>
  <br>
  ![Screenshot](./assets/images/tie2.jpg)
  
  

  ## Features
 
 * Unique character and background sprites each with exclusive animations. 
 * Each character has a distinct set of strengths and weaknesses. 
 * 1-player mode with a CPU opponent at three difficulty levels, or 2-player local versus.
 * Fighters turn to face each other, so attacks work from either side.
 * Sound effects, a looping soundtrack, a 3-2-1-FIGHT countdown, hit sparks and screen shake.
 * Pause, rematch and main-menu screens.
 * UI incorporates a game timer that counts down from 60 seconds and displays the remaining time. 
   There is also a health bar component which displays the amount of damage each character has taken, as well as their amount of remaining health. 
 * When a character's health bar reaches zero text is displayed declaring which player won. 
   In the event that the timer reaches zero and neither player has sustained damage, text is displayed declaring a tie. 
 * Each character has unique sprite animations for idle, run and jump movements. There are also special animations that confirm when a player is hit and when they have lost.  

  ## License

  This project is licensed under the MIT license. See [LICENSE](LICENSE).
