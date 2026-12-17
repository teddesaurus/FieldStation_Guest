"""Starter public-domain reading collection and optional Gutenberg acquisition shelf.
Catalog entries are suggestions, not claims that the text is installed.
"""
# Complete short works (original historical texts; modernized typography).
POEMS = {
 'sonnet18': ('Sonnet 18','William Shakespeare','Poetry', '''Shall I compare thee to a summer’s day?
Thou art more lovely and more temperate:
Rough winds do shake the darling buds of May,
And summer’s lease hath all too short a date:

Sometime too hot the eye of heaven shines,
And often is his gold complexion dimmed;
And every fair from fair sometime declines,
By chance, or nature’s changing course, untrimmed:

But thy eternal summer shall not fade,
Nor lose possession of that fair thou ow’st;
Nor shall Death brag thou wander’st in his shade
When in eternal lines to time thou grow’st:

So long as men can breathe or eyes can see,
So long lives this, and this gives life to thee.''','Shakespeare, Sonnets (1609); transcription from the installed ConTeXt sample shakespeare-en.tex.'),
 'sonnet116': ('Sonnet 116','William Shakespeare','Poetry','''Let me not to the marriage of true minds
Admit impediments. Love is not love
Which alters when it alteration finds,
Or bends with the remover to remove:
O no! it is an ever-fixed mark
That looks on tempests and is never shaken;
It is the star to every wandering bark,
Whose worth’s unknown, although his height be taken.
Love’s not Time’s fool, though rosy lips and cheeks
Within his bending sickle’s compass come:
Love alters not with his brief hours and weeks,
But bears it out even to the edge of doom.
If this be error and upon me proved,
I never writ, nor no man ever loved.''','Shakespeare, Sonnets (1609); modernized transcription, edition not independently collated.'),
 'tyger': ('The Tyger','William Blake','Poetry','''Tyger Tyger, burning bright,
In the forests of the night;
What immortal hand or eye,
Could frame thy fearful symmetry?

In what distant deeps or skies
Burnt the fire of thine eyes?
On what wings dare he aspire?
What the hand, dare seize the fire?

And what shoulder, & what art,
Could twist the sinews of thy heart?
And when thy heart began to beat,
What dread hand? & what dread feet?

What the hammer? what the chain,
In what furnace was thy brain?
What the anvil? what dread grasp,
Dare its deadly terrors clasp!

When the stars threw down their spears
And water’d heaven with their tears:
Did he smile his work to see?
Did he who made the Lamb make thee?

Tyger Tyger burning bright,
In the forests of the night:
What immortal hand or eye,
Dare frame thy fearful symmetry?''','Blake, Songs of Experience (1794); transcription, edition not independently collated.'),
 'lamb': ('The Lamb','William Blake','Poetry','''Little Lamb who made thee
Dost thou know who made thee
Gave thee life & bid thee feed.
By the stream & o’er the mead;
Gave thee clothing of delight,
Softest clothing wooly bright;
Gave thee such a tender voice,
Making all the vales rejoice!
Little Lamb who made thee
Dost thou know who made thee

Little Lamb I’ll tell thee,
Little Lamb I’ll tell thee!
He is called by thy name,
For he calls himself a Lamb:
He is meek & he is mild,
He became a little child:
I a child & thou a lamb,
We are called by his name.
Little Lamb God bless thee.
Little Lamb God bless thee.''','Blake, Songs of Innocence (1789); transcription, edition not independently collated.'),
 'ozymandias': ('Ozymandias','Percy Bysshe Shelley','Poetry','''I met a traveller from an antique land,
Who said—“Two vast and trunkless legs of stone
Stand in the desert. . . . Near them, on the sand,
Half sunk a shattered visage lies, whose frown,
And wrinkled lip, and sneer of cold command,
Tell that its sculptor well those passions read
Which yet survive, stamped on these lifeless things,
The hand that mocked them, and the heart that fed;
And on the pedestal, these words appear:
My name is Ozymandias, King of Kings;
Look on my Works, ye Mighty, and despair!
Nothing beside remains. Round the decay
Of that colossal Wreck, boundless and bare
The lone and level sands stretch far away.”''','Shelley, The Examiner (1818); transcription, edition not independently collated.'),
}
# Gutenberg identifiers are curated leads; downloader checks actual title and author header.
SHELF = [
 (11,'Alice’s Adventures in Wonderland','Lewis Carroll','Fiction'),(12,'Through the Looking-Glass','Lewis Carroll','Fiction'),(1342,'Pride and Prejudice','Jane Austen','Fiction'),(158,'Emma','Jane Austen','Fiction'),(161,'Sense and Sensibility','Jane Austen','Fiction'),(345,'Dracula','Bram Stoker','Fiction'),(84,'Frankenstein','Mary Shelley','Fiction'),(2701,'Moby Dick','Herman Melville','Fiction'),(98,'A Tale of Two Cities','Charles Dickens','Fiction'),(1400,'Great Expectations','Charles Dickens','Fiction'),(1260,'Jane Eyre','Charlotte Brontë','Fiction'),(768,'Wuthering Heights','Emily Brontë','Fiction'),(46,'A Christmas Carol','Charles Dickens','Fiction'),(74,'The Adventures of Tom Sawyer','Mark Twain','Fiction'),(76,'Adventures of Huckleberry Finn','Mark Twain','Fiction'),(35,'The Time Machine','H. G. Wells','Fiction'),(36,'The War of the Worlds','H. G. Wells','Fiction'),(164,'Twenty Thousand Leagues under the Seas','Jules Verne','Fiction'),(103,'Around the World in Eighty Days','Jules Verne','Fiction'),(43,'The Strange Case of Dr. Jekyll and Mr. Hyde','Robert Louis Stevenson','Fiction'),(120,'Treasure Island','Robert Louis Stevenson','Fiction'),(174,'The Picture of Dorian Gray','Oscar Wilde','Fiction'),(514,'Little Women','Louisa May Alcott','Fiction'),(45,'Anne of Green Gables','L. M. Montgomery','Fiction'),(113,'The Secret Garden','Frances Hodgson Burnett','Fiction'),(55,'The Wonderful Wizard of Oz','L. Frank Baum','Fiction'),(16,'Peter Pan','J. M. Barrie','Fiction'),(2781,'Just So Stories','Rudyard Kipling','Fiction'),(236,'The Jungle Book','Rudyard Kipling','Fiction'),(1998,'Thus Spake Zarathustra','Friedrich Nietzsche','Philosophy'),(1497,'The Republic','Plato','Philosophy'),(1656,'Apology','Plato','Philosophy'),(2680,'Meditations','Marcus Aurelius','Philosophy'),(5827,'The Problems of Philosophy','Bertrand Russell','Philosophy'),(1232,'The Prince','Niccolò Machiavelli','Political thought'),(3300,'An Inquiry into the Nature and Causes of the Wealth of Nations','Adam Smith','Economics'),(7370,'Second Treatise of Government','John Locke','Political thought'),(205,'Walden','Henry David Thoreau','Nature & philosophy'),(71,'On the Duty of Civil Disobedience','Henry David Thoreau','Political thought'),(1228,'On the Origin of Species','Charles Darwin','Natural history'),(944,'The Voyage of the Beagle','Charles Darwin','Natural history'),(100,'The Complete Works of William Shakespeare','William Shakespeare','Drama & poetry'),(1041,'Shakespeare’s Sonnets','William Shakespeare','Poetry'),(1322,'Leaves of Grass','Walt Whitman','Poetry'),(1065,'The Raven','Edgar Allan Poe','Poetry'),(20,'Paradise Lost','John Milton','Poetry'),(1727,'The Odyssey','Homer','Epic'),(2199,'The Iliad','Homer','Epic'),(996,'Don Quixote','Miguel de Cervantes','Fiction'),(2600,'War and Peace','Leo Tolstoy','Fiction'),(1399,'Anna Karenina','Leo Tolstoy','Fiction'),(2554,'Crime and Punishment','Fyodor Dostoyevsky','Fiction'),(28054,'The Brothers Karamazov','Fyodor Dostoyevsky','Fiction'),(2500,'Siddhartha','Hermann Hesse','Fiction'),(14838,'The Notebooks of Leonardo da Vinci','Leonardo da Vinci','Art & engineering'),(23776,'Calculus Made Easy','Silvanus P. Thompson','Mathematics'),(16713,'Flatland','Edwin A. Abbott','Mathematics & fiction'),(1661,'The Adventures of Sherlock Holmes','Arthur Conan Doyle','Fiction'),(4300,'Ulysses','James Joyce','Fiction'),(2814,'Dubliners','James Joyce','Fiction'),(2148,'The Works of Edgar Allan Poe, Volume 1','Edgar Allan Poe','Fiction & poetry'),(244,'A Study in Scarlet','Arthur Conan Doyle','Fiction'),(1184,'The Count of Monte Cristo','Alexandre Dumas','Fiction'),(1257,'The Three Musketeers','Alexandre Dumas','Fiction'),(2591,'Grimms’ Fairy Tales','Jacob and Wilhelm Grimm','Folklore'),(21,'Aesop’s Fables','Aesop','Folklore'),(159,'The Island of Doctor Moreau','H. G. Wells','Fiction'),(135,'Les Misérables','Victor Hugo','Fiction'),(132,'The Art of War','Sun Tzu','History'),(9960,'The Story of My Life','Helen Keller','Memoir'),(146,'A Little Princess','Frances Hodgson Burnett','Fiction'),(1513,'Romeo and Juliet','William Shakespeare','Drama'),(1514,'A Midsummer Night’s Dream','William Shakespeare','Drama'),(1533,'Macbeth','William Shakespeare','Drama')]

# Additional catalog records checked against Gutenberg's subject shelves and ebook pages.
SHELF += [
 (5605,'The Power of Movement in Plants','Charles Darwin','Botany'),
 (11365,"The Fern Lover's Companion",'George Henry Tilton','Botany'),
 (20390,'Elements of Structural and Systematic Botany','Douglas Houghton Campbell','Botany'),
 (28764,'Getting Acquainted with the Trees','J. Horace McFarland','Natural history'),
 (21076,'The First Six Books of the Elements of Euclid','Euclid','Mathematics'),
 (38769,'A Course of Pure Mathematics','G. H. Hardy','Mathematics'),
 (15114,'An Investigation of the Laws of Thought','George Boole','Logic'),
 (21016,'Essays on the Theory of Numbers','Richard Dedekind','Mathematics'),
 (41568,'An Introduction to Mathematics','Alfred North Whitehead','Mathematics'),
 (17384,'The Foundations of Geometry','David Hilbert','Mathematics'),
 (19499,'Music Notation and Terminology','Karl Wilson Gehrkens','Music'),
 (30560,'Music: An Art and a Language','Walter Raymond Spalding','Music'),
 (65500,'Essentials of Music Theory: Elementary','Carl E. Gardner','Music'),
 (25267,'Astronomy for Amateurs','Camille Flammarion','Astronomy'),
 (6630,'Curiosities of the Sky','Garrett Putman Serviss','Astronomy'),
 (28752,'Pleasures of the Telescope','Garrett Putman Serviss','Astronomy'),
 (28247,'A Popular History of Astronomy During the Nineteenth Century','Agnes M. Clerke','Astronomy'),
 (23300,'Half-Hours with the Stars','Richard A. Proctor','Astronomy'),
 (68391,'Round the Year with the Stars','Garrett Putman Serviss','Astronomy'),
 (77004,'The Story of the Sun, Moon, and Stars','Agnes Giberne','Astronomy'),
 (25973,'Birds of the Rockies','Leander S. Keyser','Natural history'),
 (20778,'Sylva; Or, A Discourse of Forest Trees. Vol. 1','John Evelyn','Forestry'),
]
